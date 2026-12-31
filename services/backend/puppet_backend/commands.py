"""What the user asks an agent to do, from the request to its final status (docs/assessment/06).

Every function works in a transaction that is limited to one tenant, and is given the time.
"""

from datetime import datetime, timedelta, timezone
from typing import NamedTuple
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from pydantic import ValidationError
from pydantic_core import from_json

from . import tasks
from .agents import agent_views, is_running
from .contract import MAX_EVENT_BYTES, REASONS, VERSION, AgentView, CommandView, RequestRejected, Strict, parse_request

UNCONFIRMED_AFTER = timedelta(minutes=2)  # after the handing over
ANSWER_LATE_BY = timedelta(seconds=10)  # after the expiry, so that the connector's own answer can arrive first
OPEN = "status in ('pending', 'acknowledged')"


def text(t: datetime | None) -> str | None:
    return t and t.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _view(c: dict) -> CommandView:
    return CommandView(gesture=c["body"].get("gesture"), **{f: text(c[f]) if isinstance(c[f], datetime) else c[f] for f in CommandView.model_fields if f != "gesture"})


def view(conn: psycopg.Connection, command_id: UUID) -> CommandView | None:
    row = _row(conn, command_id)
    return row and _view(row)


def _row(conn: psycopg.Connection, command_id: UUID) -> dict | None:
    return conn.cursor(row_factory=dict_row).execute("select * from commands where command_id = %s for update", [command_id]).fetchone()


# The life of a command


def insert(conn: psycopg.Connection, tenant_id: UUID, user_id: UUID, command_id: UUID, agent_id: UUID, session_id: str | None, kind: str, body: dict,
           now: datetime, expires_at: datetime | None, outcome: tuple[str, str | None] | None = None, reason: str | None = None) -> bool:
    """Records a command, and its result when that is known at once. False when the identifier is taken."""
    made = conn.execute("insert into commands (tenant_id, command_id, agent_id, session_id, type, body, issued_by, issued_at, expires_at, reason)"
                        " values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) on conflict do nothing",
                        [tenant_id, command_id, agent_id, session_id, kind, Jsonb(body), user_id, now, expires_at, reason]).rowcount == 1
    if made and outcome:
        finish(conn, command_id, *outcome, now)
    return made


def finish(conn: psycopg.Connection, command_id: UUID, status: str, reason: str | None, at: datetime, confirmed_by: str | None = None) -> None:
    """Does nothing to a command that is over."""
    conn.execute(f"update commands set status = %s, reason = %s, finished_at = %s, confirmed_by = %s, outcome_known = %s,"
                 f" delivered_at = case when %s and type <> 'feedback.positive' then %s::timestamptz end where command_id = %s and {OPEN}",
                 [status, reason, at, confirmed_by, reason != "no_confirmation", status == "succeeded", at, command_id])


def apply(conn: psycopg.Connection, command_id: str | None, agent_id: UUID, kind: str, payload: dict, at: datetime, now: datetime) -> None:
    """One of the three events with which a connector answers a command."""
    try:
        c = _row(conn, UUID(command_id or ""))
    except ValueError:
        return
    if c is None or c["agent_id"] != agent_id:
        return
    at, is_open = min(at, now), c["finished_at"] is None  # a wrong clock must not put it off
    if kind == "command.acknowledged":
        conn.execute("update commands set status = 'acknowledged', acknowledged_at = %s where command_id = %s and status = 'pending'", [at, c["command_id"]])
    elif kind == "command.handed_over":
        conn.execute(f"update commands set handed_over_at = %s, reason = null where command_id = %s and handed_over_at is null and {OPEN}", [at, c["command_id"]])
    elif not is_open:
        if not c["outcome_known"]:
            conn.execute("update commands set late_result = %s where command_id = %s and late_result is null", [payload["status"], c["command_id"]])
    elif payload["status"] == "succeeded" and c["status"] == "pending":
        conn.execute("update commands set flagged = true where command_id = %s", [c["command_id"]])
    else:
        reason = payload["reason"]
        finish(conn, c["command_id"], payload["status"], reason if reason is None or reason in REASONS else "connector_error", at, payload["confirmed_by"])


def expire(conn: psycopg.Connection, now: datetime) -> None:
    """Closes what nobody has answered for too long. We then do not know whether it arrived. Also moves on the tasks that wait for others."""
    conn.execute(f"update commands set status = 'timed_out', reason = 'no_confirmation', outcome_known = false, finished_at = %s"
                 f" where {OPEN} and coalesce(handed_over_at + %s, expires_at + %s) <= %s", [now, UNCONFIRMED_AFTER, ANSWER_LATE_BY, now])
    tasks.settle(conn, now)


def outbox(conn: psycopg.Connection, connector_id: UUID, stream_id: UUID, now: datetime) -> list[tuple[str, dict]]:
    """What a connector has to be told, the oldest first.

    A command goes to one queue only. A connector with a new queue has lost its memory, and may have carried it out already.
    """
    expire(conn, now)
    rows = conn.cursor(row_factory=dict_row).execute(
        f"select c.* from commands c join agents a using (tenant_id, agent_id) where a.connector_id = %s and c.{OPEN} and expires_at > %s"
        " and (sent_to is null or (sent_to = %s and (acknowledged_at is null or (withdraw_requested and handed_over_at is null)))) order by number",
        [connector_id, now, stream_id]).fetchall()
    out = []
    for c in rows:
        if c["acknowledged_at"] is None:
            body = c["body"]
            if c["type"] == "feedback.corrective" and body["text"] is None:
                body = body | {"text": _sentence(conn, body["about"])}
            conn.execute("update commands set sent_to = %s where command_id = %s and sent_to is null", [stream_id, c["command_id"]])
            out.append(("command.send", {"command_id": c["command_id"], "type": c["type"], "agent_id": c["agent_id"], "session_id": c["session_id"],
                                         "issued_at": text(c["issued_at"]), "expires_at": text(c["expires_at"]), "payload": body}))
        if c["withdraw_requested"]:
            out.append(("command.withdraw", {"command_id": c["command_id"]}))
    return out


def _sentence(conn: psycopg.Connection, about: dict) -> str:
    call = conn.execute("select r.payload ->> 'summary' from events e join events r on r.type = 'tool.requested' and r.agent_id = e.agent_id"
                        " and r.session_id = e.session_id and r.tool_call_id = e.tool_call_id where e.event_id = %s", [about["event_id"]]).fetchone()
    return f"The user marks this step as wrong: {call[0]}." if call else "The user marks something in this session as wrong."


# What the user may ask

RUNNING_LIMIT, IDLE_LIMIT, AT_ONCE_LIMIT = timedelta(minutes=10), timedelta(hours=24), timedelta(seconds=15)
WITHOUT_SESSION = {"task.assign", "feedback.positive", "disconnect"}
MESSAGES = {
    "invalid_request": "This request could not be read.",
    "unknown_agent": "This agent is not in your classroom.",
    "not_allowed": "This is not allowed.",
    "id_conflict": "This command was already sent with different content.",
    "too_large": "This text is too long.",
    "unsupported_version": "This page is out of date. Load it again.",
    "too_late": "This command can no longer be withdrawn.",
}


class Asker(NamedTuple):
    tenant_id: UUID
    user_id: UUID
    role: str


class Rejected(Exception):
    def __init__(self, code: str, field: str | None = None, message: str | None = None):
        self.code, self.field, self.message = code, field, message or MESSAGES[code]


def handle(conn: psycopg.Connection, who: Asker, request: bytes, now: datetime) -> tuple[str, Strict]:
    """Answers one request of the web client with the type and payload of one message."""
    raw = _raw(request)
    asked = raw.get("payload") if isinstance(raw.get("payload"), dict) else {}
    try:
        if who.role == "viewer":
            raise Rejected("not_allowed", message="You can watch this classroom, but not send anything to its agents.")
        message = _parse(request, raw)
        expire(conn, now)
        answer = _ANSWERS[message.type](conn, who, message.payload, now)
        expire(conn, now)  # tasks may have waited for this
        return ("agent.state_changed", answer) if isinstance(answer, AgentView) else ("command.updated", _view(answer))
    except Rejected as r:
        if asked.get("type") == "cancel":
            conn.execute("insert into audit (tenant_id, audit_id, actor_kind, actor_id, action, target_kind, target_id, command_id, outcome, hash)"
                         " values (%s, 0, 'user', %s, 'cancel', 'agent', %s, %s, 'rejected', '')",
                         [who.tenant_id, str(who.user_id), str(_uuid(asked.get("agent_id")) or ""), _uuid(asked.get("command_id"))])
        return "request.rejected", RequestRejected(code=r.code, message=r.message, field=r.field, command_id=_uuid(asked.get("command_id")), can_retry=False)


def _raw(request: bytes) -> dict:
    try:
        raw = from_json(request) if len(request) <= MAX_EVENT_BYTES else None
    except ValueError:
        raw = None
    return raw if isinstance(raw, dict) else {}


def _uuid(value) -> UUID | None:
    try:
        return UUID(value)
    except (ValueError, TypeError, AttributeError):
        return None


def _parse(request: bytes, raw: dict):
    if len(request) > MAX_EVENT_BYTES:
        raise Rejected("too_large")
    if isinstance(raw.get("schema_version"), str) and raw["schema_version"] != VERSION:
        raise Rejected("unsupported_version", "schema_version")
    try:
        return parse_request(request)
    except ValidationError as e:
        error = e.errors(include_url=False, include_context=False, include_input=False)[0]
        # The place starts with the type of the request, and for command.send the type of the command follows its payload.
        place = [str(part) for part in error["loc"]][1:]
        if place[:1] == ["payload"]:
            place = place[2 if raw.get("type") == "command.send" else 1:]
        names = []
        for part in place:
            if not part.replace("_", "").isalnum() or part != part.lower():
                break  # the name of a class, or something odd that was sent
            names.append(part)
        field = "type" if error["type"].startswith("union_tag") else ".".join(names)[:200]
        raise Rejected("too_large" if error["type"] == "string_too_long" else "invalid_request", field or None) from None


def _send(conn: psycopg.Connection, who: Asker, p, now: datetime) -> dict:
    agent = next((a for a in agent_views(conn, now) if a.agent_id == p.agent_id), None)
    if agent is None:
        raise Rejected("unknown_agent", "agent_id")
    body = p.payload.model_dump(mode="json")
    if known := _row(conn, p.command_id):
        if (known["type"], known["agent_id"], known["session_id"], known["body"]) != (p.type, p.agent_id, p.session_id, body):
            raise Rejected("id_conflict", "command_id")
        return known
    if body.get("remember"):  # open decision Q-B07
        raise Rejected("not_allowed", "payload.remember", "Instructions for later sessions are not available yet.")
    if body.get("confirmed") is False:
        raise Rejected("invalid_request", "payload.confirmed", "Stopping the work needs your confirmation.")
    if p.session_id is None and p.type not in WITHOUT_SESSION:
        raise Rejected("invalid_request", "session_id")
    if (about := body.get("about")) and not conn.execute("select 1 from events where event_id = %s and agent_id = %s", [about.get("event_id"), p.agent_id]).fetchone():
        raise Rejected("invalid_request", "payload.about", "This event does not belong to this agent.")  # signals follow with phase B4

    running = is_running(agent)
    outcome = _known_at_once(agent, p.type, p.session_id, body, agent.last_known_state or agent.state, running)
    reason = "waiting_for_agent" if not running and p.type in ("message.send", "feedback.corrective", "task.assign") else None
    limit = (AT_ONCE_LIMIT if p.type in ("resume", "disconnect", "feedback.positive") else IDLE_LIMIT if p.type == "task.assign" else
             RUNNING_LIMIT if running or p.type in ("pause", "cancel") else IDLE_LIMIT)
    expires_at = now + limit
    if p.type == "task.assign":
        blocked = tasks.waits_for(conn, p.payload.depends_on)
        if blocked is None:
            raise Rejected("invalid_request", "payload.depends_on", "One of these tasks does not exist." if p.command_id not in p.payload.depends_on
                           else "A task cannot wait for itself.")
        if blocked == "cancelled":
            outcome = outcome or ("failed", "dependency_cancelled")
        elif blocked == "open" and outcome is None:
            reason, expires_at = "waiting_dependency", None
    if not insert(conn, who.tenant_id, who.user_id, p.command_id, p.agent_id, p.session_id, p.type, body, now, expires_at, outcome, reason):
        return _send(conn, who, p, now)  # the same request arrived twice at the same time
    if p.type == "task.assign":
        tasks.add(conn, who.tenant_id, p.command_id, p.agent_id, p.payload.title, p.payload.check_kind, p.payload.depends_on)
    return _row(conn, p.command_id)


def _known_at_once(agent: AgentView, kind: str, session_id: str | None, body: dict, state: str, running: bool) -> tuple[str, str | None] | None:
    """The result, when there is no need to ask the connector."""
    if agent.capabilities[kind].level == "unsupported":
        return "unsupported", "not_supported"
    if kind == "feedback.positive":
        return "succeeded", None  # recording it is all there is to do
    if kind == "task.assign":
        return None
    if agent.reason == "disconnected":
        return "failed", "disconnected"
    if session_id is not None and session_id != agent.session_id:
        return "failed", "session_changed"
    if session_id is not None and state in ("ended", "crashed"):
        return "failed", "session_ended"
    if kind == "feedback.corrective" and body["text"] is None and body["about"] is None:
        return "failed", "nothing_to_deliver"
    if kind == "pause" and agent.pause != "none":
        return "failed", "already_held"
    if agent.state == "unknown":
        return None  # the connector knows better
    if kind in ("pause", "cancel") and not running:
        return "failed", "nothing_to_hold" if kind == "pause" else "nothing_running"
    if kind == "resume" and agent.pause == "none":
        return "failed", "not_held"
    return None


def _known(conn: psycopg.Connection, command_id: UUID) -> dict:
    c = _row(conn, command_id)
    if c is None:
        raise Rejected("invalid_request", "command_id", "This command does not exist.")
    return c


def _withdraw(conn: psycopg.Connection, who: Asker, p, now: datetime) -> dict:
    c = _known(conn, p.command_id)
    if c["reason"] != "withdrawn":
        if c["finished_at"] or c["handed_over_at"]:
            raise Rejected("too_late", "command_id")
        if c["sent_to"] is None:
            finish(conn, p.command_id, "failed", "withdrawn", now)
        else:  # only the connector can say whether it was in time
            conn.execute("update commands set withdraw_requested = true where command_id = %s", [p.command_id])
    return _row(conn, p.command_id)


def _mark_effect(conn: psycopg.Connection, who: Asker, p, now: datetime) -> dict:
    if _known(conn, p.command_id)["delivered_at"] is None:
        raise Rejected("not_allowed", "command_id", "This command did not reach the agent.")
    conn.execute("update commands set acted_on = %s where command_id = %s", [p.verdict, p.command_id])
    return _row(conn, p.command_id)


def _change_task(change, refusal: str):
    def answer(conn: psycopg.Connection, who: Asker, p, now: datetime) -> AgentView:
        found = conn.execute("select agent_id from tasks where task_id = %s for update", [p.task_id]).fetchone()
        if found is None:
            raise Rejected("invalid_request", "task_id", "This task does not exist.")
        if not change(conn, p.task_id, now):
            raise Rejected("not_allowed", "task_id", refusal)
        expire(conn, now)
        return next(a for a in agent_views(conn, now) if a.agent_id == found[0])
    return answer


_ANSWERS = {"command.send": _send, "command.withdraw": _withdraw, "command.mark_effect": _mark_effect,
            "task.accept": _change_task(tasks.accept, "This task was not started, or it was cancelled."),
            "task.reopen": _change_task(tasks.reopen, "This task is not finished.")}


def history(conn: psycopg.Connection, agent_id: UUID, now: datetime) -> list[dict] | None:
    """Everything the user asked of an agent, the newest first, with the text. None when there is no such agent."""
    if not conn.execute("select 1 from agents where agent_id = %s", [agent_id]).fetchone():
        return None
    expire(conn, now)
    rows = conn.cursor(row_factory=dict_row).execute("select c.*, t.started_at, t.basis, t.finished_at as done_at, t.cancelled_at from commands c"
                                                     " left join tasks t on t.tenant_id = c.tenant_id and t.task_id = c.command_id"
                                                     " where c.agent_id = %s order by number desc limit 200", [agent_id])
    return [{"command": _view(c), "payload": c["body"]} | ({"task": {
        "started_at": text(c["started_at"]), "basis": c["basis"], "finished_at": text(c["done_at"]), "cancelled_at": text(c["cancelled_at"])}}
        if c["type"] == "task.assign" else {}) for c in rows]
