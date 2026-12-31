"""What the user asks an agent to do, from the request to its final status (docs/assessment/06).

Every function works in a transaction that is limited to one tenant, and is given the time.
"""

from datetime import datetime, timedelta, timezone
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .contract import REASONS, CommandView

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
    """Closes what nobody has answered for too long. We then do not know whether it arrived."""
    conn.execute(f"update commands set status = 'timed_out', reason = 'no_confirmation', outcome_known = false, finished_at = %s"
                 f" where {OPEN} and coalesce(handed_over_at + %s, expires_at + %s) <= %s", [now, UNCONFIRMED_AFTER, ANSWER_LATE_BY, now])
