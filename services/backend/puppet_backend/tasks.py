"""Homework: tasks, what they wait for, and when they count as finished (docs/assessment/05, section 3, and 06, section 5).

The end of a turn never proves that a task is done. Only the user, or a check that the task named, can say so to the tasks that wait for it.
"""

from datetime import datetime, timedelta
from uuid import UUID

import psycopg

from .agents import DEPENDENCY_OPEN, agent_views, is_running

LIMIT = timedelta(hours=24)  # from when nothing is left to wait for
WAITING = "c.type = 'task.assign' and c.status = 'pending' and c.reason = 'waiting_dependency'"
CANCELLED = "(d.cancelled_at is not null or exists (select from commands f where f.command_id = d.task_id and f.status in ('failed', 'unsupported')))"
DEPENDENCIES = "from task_dependencies w join tasks d on d.tenant_id = w.tenant_id and d.task_id = w.depends_on where w.task_id = c.command_id"


def waits_for(conn: psycopg.Connection, depends_on: list[UUID]) -> str | None:
    """none, open or cancelled. None when one of the tasks does not exist."""
    found = conn.execute(f"select {DEPENDENCY_OPEN}, {CANCELLED} from tasks d where d.task_id = any(%s)", [depends_on]).fetchall()
    if len(found) < len(set(depends_on)):
        return None
    return "cancelled" if any(c for _, c in found) else "open" if any(o for o, _ in found) else "none"


def add(conn: psycopg.Connection, tenant_id: UUID, task_id: UUID, agent_id: UUID, title: str, check_kind: str | None, depends_on: list[UUID]) -> None:
    conn.execute("insert into tasks (tenant_id, task_id, agent_id, title, check_kind) values (%s, %s, %s, %s, %s)", [tenant_id, task_id, agent_id, title, check_kind])
    conn.execute("insert into task_dependencies select %s, %s, * from (select distinct unnest(%s::uuid[])) d", [tenant_id, task_id, depends_on])


def settle(conn: psycopg.Connection, now: datetime) -> None:
    """Gives up the tasks that waited for a cancelled one, and lets go those with nothing left to wait for."""
    while conn.execute(f"update commands c set status = 'failed', reason = 'dependency_cancelled', finished_at = %s where {WAITING}"
                       f" and exists (select {DEPENDENCIES} and {CANCELLED})", [now]).rowcount:
        pass  # others may have waited for these
    free = conn.execute(f"select command_id, agent_id from commands c where {WAITING} and not exists (select {DEPENDENCIES} and {DEPENDENCY_OPEN})").fetchall()
    if free:
        running = {a.agent_id for a in agent_views(conn, now) if is_running(a)}
        for task_id, agent_id in free:
            conn.execute("update commands set expires_at = %s, reason = %s where command_id = %s and expires_at is null",
                         [now + LIMIT, None if agent_id in running else "waiting_for_agent", task_id])


def follow(conn: psycopg.Connection, event, at: datetime) -> None:
    """What the start or the end of a turn means for a task. at is when it happened."""
    if event.type == "turn.started":
        if event.task_id is not None:
            conn.execute("update tasks set started_at = coalesce(started_at, %s) where task_id::text = %s and agent_id = %s", [at, event.task_id, event.agent_id])
        return
    here = [event.stream_id, event.agent_id, event.session_id, event.sequence]
    start = conn.execute("select e.sequence, t.task_id, t.check_kind from events e left join tasks t on t.task_id::text = e.task_id and t.agent_id = e.agent_id"
                         " where e.stream_id = %s and e.agent_id = %s and e.session_id = %s and e.sequence < %s and e.type = 'turn.started'"
                         " order by e.sequence desc limit 1", here).fetchone()
    if start is None or start[1] is None:
        return
    since, task_id, check_kind = start
    if event.payload.outcome == "cancelled":
        conn.execute("update tasks set cancelled_at = %s where task_id = %s and basis is null", [at, task_id])
    elif event.payload.outcome == "completed":
        passed = check_kind and conn.execute(
            "with turn as (select * from events where stream_id = %s and agent_id = %s and session_id = %s and sequence < %s and sequence > %s),"
            " checks as (select asked.sequence, done.type from turn asked join turn done on done.tool_call_id = asked.tool_call_id"
            "  and done.type in ('tool.succeeded', 'tool.failed') where asked.type = 'tool.requested' and asked.payload ->> 'check_kind' = %s"
            "  order by done.sequence desc limit 1)"
            " select type = 'tool.succeeded' and sequence > coalesce((select max(sequence) from turn where type = 'tool.succeeded'"
            "  and payload -> 'changed_files' <> '[]'), 0) from checks", [*here, since, check_kind]).fetchone()
        conn.execute("update tasks set basis = %s, finished_at = %s where task_id = %s and basis is null and cancelled_at is null",
                     ["check_passed" if passed and passed[0] else "agent_reported", at, task_id])


def accept(conn: psycopg.Connection, task_id: UUID, now: datetime) -> bool:
    """False when it was never started, or was cancelled."""
    return conn.execute("update tasks set basis = 'user_accepted', finished_at = %s where task_id = %s and started_at is not null and cancelled_at is null",
                        [now, task_id]).rowcount == 1


def reopen(conn: psycopg.Connection, task_id: UUID, now: datetime) -> bool:
    """False when it is not finished. Tasks that were let go because of it are not called back."""
    return conn.execute("update tasks set basis = null, finished_at = null where task_id = %s and basis is not null", [task_id]).rowcount == 1
