"""The agents of one tenant as the web client sees them (AgentView in document 05), worked out from the stored events."""

from datetime import datetime, timezone

import psycopg
from psycopg.rows import dict_row

from .contract import AgentView
from .state import CONNECTOR_SILENT, AgentState

COMMANDS = ("feedback.corrective", "feedback.positive", "task.assign", "message.send", "pause", "resume", "disconnect", "cancel")
WATCH_ONLY = {c: {"level": "unsupported", "why": "This version only watches the agent."} for c in COMMANDS}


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
    views = []
    for agent_id, a in agents.items():
        link = links[a["connector_id"]]
        states[agent_id].set_link(link["link"], link["since"])
        view = states[agent_id].view(now)
        views.append(AgentView(agent_id=agent_id, name=a["name"], platform=a["platform"], task=None, capabilities=WATCH_ONLY,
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
