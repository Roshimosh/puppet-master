"""The agents of one tenant as the web client sees them (AgentView in document 05), worked out from the stored events."""

import re
from datetime import datetime, timezone

import psycopg
from psycopg.rows import dict_row

from .contract import AgentView, CurrentTask
from .state import CONNECTOR_SILENT, AgentState

SAVED = {"level": "supported", "why": "Saved to its record. The agent is not told."}
WHAT_WORKS = {
    "feedback.corrective": {"level": "supported", "why": "Reaches the agent after its next tool call."},
    "feedback.positive": SAVED,
    "task.assign": {"level": "partial", "why": "Starts when a turn ends. Waking an idle agent is switched off."},
    "message.send": {"level": "partial", "why": "Arrives after the next tool call. Waking an idle agent is switched off."},
    "pause": {"level": "partial", "why": "Holds the next tool call. It cannot stop a reply or a command that is already running."},
    "resume": {"level": "supported", "why": "Lets the held call run."},
    "disconnect": {"level": "supported", "why": "Stops sharing. The agent keeps running."},
    "cancel": {"level": "partial", "why": "Ends the turn at the next tool call. The session stays open."},
}


DEPENDENCY_OPEN = "coalesce(d.basis, '') not in ('user_accepted', 'check_passed')"  # what only the agent calls done does not count


def is_running(agent: AgentView) -> bool:
    return (agent.last_known_state or agent.state) in ("working", "waiting", "held")


def capabilities(platform: str | None, version: str | None) -> dict:
    if platform != "claude_code":
        why = "This platform cannot receive it yet."
    elif not re.fullmatch(r"\d+\.\d+\.\d+", version or "") or tuple(map(int, version.split("."))) < (0, 2, 0):
        why = "This version of the connector only watches the agent."
    else:
        return WHAT_WORKS
    return {c: {"level": "unsupported", "why": why} for c in WHAT_WORKS} | {"feedback.positive": SAVED}


def agent_views(conn: psycopg.Connection, now: datetime) -> list[AgentView]:
    """conn must be limited to one tenant already.

    ponytail: reads every stored event each time. Keep the facts in the agents table when that becomes slow.
    """
    rows = conn.cursor(row_factory=dict_row)
    links = {c["connector_id"]: c for c in rows.execute(
        "select distinct on (connector_id) c.*, s.stream_id, s.confirmed, s.catch_from, s.catch_to, s.connected_at"
        " from connectors c join streams s using (tenant_id, connector_id) order by connector_id, s.connected_at desc")}
    for c in links.values():
        c["link"], c["since"] = _link(c, now)
    agents = {a["agent_id"]: a for a in rows.execute("select * from agents order by created_at, agent_id")}
    states: dict = {}
    for e in rows.execute(
            "select e.*, s.created_at as stream_started from ("
            " select connector_id, stream_id, sequence, agent_id, event_id, type, session_id, subagent_id, tool_call_id, evidence, payload,"
            " least(occurred_at, received_at) as at from events"  # a wrong clock must not keep an agent alive
            " union all select connector_id, stream_id, sequence, agent_id, null, 'events.lost', null, null, null, 'inferred', '{}', noted_at from event_gaps"
            ") e join streams s using (connector_id, stream_id) order by s.created_at, stream_id, sequence"):
        link = links[e["connector_id"]]
        if e["agent_id"] is None:
            about = [i for i in states if agents[i]["connector_id"] == e["connector_id"]]
        else:
            about = [e["agent_id"]]
            if e["agent_id"] not in states:
                states[e["agent_id"]] = AgentState(agents[e["agent_id"]]["reports"]["checks"], e["at"])
        for agent_id in about:
            state = states[agent_id]
            if link["link"] == "catching_up" and state.link == "live" and e["stream_id"] == link["stream_id"] and e["sequence"] > link["catch_from"]:
                state.set_link("catching_up", link["since"])
            state.apply(e, e["at"])
    pausing = {i for (i,) in conn.execute("select agent_id from commands where type = 'pause' and status in ('pending', 'acknowledged')")}
    # The task that was started last, or else the next one on the list.
    tasks = {agent_id: CurrentTask(task_id=task_id, title=title, blocked_by=blocked_by, steps_done=0, steps_known=0) for agent_id, task_id, title, blocked_by in conn.execute(
        "select distinct on (t.agent_id) t.agent_id, t.task_id, t.title, case when c.reason = 'waiting_dependency' then"
        " (select d.task_id from task_dependencies w join tasks d on d.tenant_id = w.tenant_id and d.task_id = w.depends_on"
        f"  where w.task_id = t.task_id and {DEPENDENCY_OPEN} order by d.task_id limit 1) end"
        " from tasks t join commands c on c.tenant_id = t.tenant_id and c.command_id = t.task_id"
        " where t.basis is null and t.cancelled_at is null and (t.started_at is not null or c.status in ('pending', 'acknowledged'))"
        " order by t.agent_id, t.started_at desc nulls last, c.number")}
    views = []
    for agent_id, a in agents.items():
        link = links[a["connector_id"]]
        states[agent_id].set_link(link["link"], link["since"])
        view = states[agent_id].view(now)
        if view["pause"] == "none" and agent_id in pausing:
            view["pause"] = "requested"
        if view["state"] == "idle" and agent_id in tasks and tasks[agent_id].blocked_by:
            view["reason"] = "waiting_dependency"
        views.append(AgentView(agent_id=agent_id, name=a["name"], platform=a["platform"], task=tasks.get(agent_id), capabilities=capabilities(a["platform"], link["version"]),
                               **view | {"since": _text(view["since"]), "last_evidence_at": _text(view["last_evidence_at"])}))
    return views


def _link(c: dict, now: datetime) -> tuple[str, datetime]:
    if c["status"] == "revoked":
        return "disconnected", c["revoked_at"] or now
    if c["disconnect_reason"]:
        return "disconnected", c["disconnected_at"]
    if now >= c["last_seen_at"] + CONNECTOR_SILENT:
        return "connector_silent", c["last_seen_at"] + CONNECTOR_SILENT
    return ("catching_up" if c["confirmed"] < c["catch_to"] else "live"), c["connected_at"]


def _text(t: datetime) -> str:
    return t.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
