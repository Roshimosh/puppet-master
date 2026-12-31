"""The connector's link: takes events in, once each and in order (docs/assessment/05, sections 5, 7 and 9)."""

import asyncio
import json
import logging
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, NamedTuple
from uuid import UUID

import psycopg
from fastapi import WebSocket
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool, PoolTimeout
from pydantic import ValidationError
from pydantic_core import from_json

from . import commands, tasks
from .contract import MAX_EVENT_BYTES, VERSION, parse_event
from .db import tenant_tx
from .state import HEARTBEAT

GAP_SECONDS = 5
FIRST_MESSAGE_SECONDS = 10
MAX_PENDING = 256  # later events kept in memory while an earlier one is missing
COLUMNS = ("event_id", "stream_id", "sequence", "agent_id", "session_id", "turn_id", "subagent_id", "task_id", "tool_call_id", "command_id",
           "caused_by", "synthetic_run_id", "type", "schema_version", "occurred_at", "time_source", "evidence", "source", "payload")

log = logging.getLogger(__name__)


class Connector(NamedTuple):
    tenant_id: UUID
    connector_id: UUID
    status: str
    synthetic: bool


class Bell:
    """Tells the open links that there may be a command to send. It may be rung from any thread."""

    def __init__(self):
        self._links: set[tuple[asyncio.AbstractEventLoop, asyncio.Event]] = set()

    @contextmanager
    def listen(self):
        link = asyncio.get_running_loop(), asyncio.Event()
        self._links.add(link)
        try:
            yield link[1]
        finally:
            self._links.discard(link)

    def ring(self) -> None:
        for loop, event in tuple(self._links):
            try:
                loop.call_soon_threadsafe(event.set)
            except RuntimeError:
                pass  # that loop has just been closed


class Refused(Exception):
    """The connection must end, with one of the codes of connection.refused."""


class Rejection(NamedTuple):
    code: str
    field: str | None = None
    event_id: UUID | None = None
    sequence: int | None = None
    agent_id: UUID | None = None


def read(text: str | None, connector: Connector, stream_id: UUID | None) -> Any:
    """The message, or a Rejection that names the problem and never repeats the content."""
    if text is None:
        return Rejection("invalid")
    if len(text) > MAX_EVENT_BYTES or len(text.encode("utf-8", "replace")) > MAX_EVENT_BYTES:
        return Rejection("too_large")
    try:
        event = parse_event(text)
    except ValidationError as e:
        error = e.errors(include_url=False, include_context=False, include_input=False)[0]
        code = {"extra_forbidden": "unknown_field", "union_tag_invalid": "unknown_type"}.get(error["type"], "invalid")
        # The first part of the place is the type of the event, except when the type itself is the problem.
        field = "type" if error["type"].startswith("union_tag") else ".".join(str(part) for part in error["loc"][1:])[:200].replace("\0", "")
        return Rejection(code, field or None, *_labels(text, stream_id))
    if stream_id is not None and event.stream_id != stream_id:
        return Rejection("invalid", "stream_id", event.event_id)  # its number belongs to the other stream
    if event.synthetic != connector.synthetic:
        return Rejection("synthetic_mismatch", "synthetic", event.event_id, getattr(event, "sequence", None), getattr(event, "agent_id", None))
    return event


def _labels(text: str, stream_id: UUID | None) -> tuple[UUID | None, int | None, UUID | None]:
    """The event_id, sequence and agent_id of a message that is not valid, as far as they can be trusted."""
    try:
        raw = from_json(text)
    except ValueError:
        return None, None, None
    if not isinstance(raw, dict):
        return None, None, None

    def uuid(name):
        try:
            return UUID(raw[name])
        except (KeyError, ValueError, TypeError, AttributeError):
            return None

    sequence = raw.get("sequence")
    ours = type(sequence) is int and 1 <= sequence < 2**53 and uuid("stream_id") == stream_id
    return uuid("event_id"), sequence if ours else None, uuid("agent_id")


class Store:
    """What one connection does in the database. The tenant and the connector come from the credential only."""

    def __init__(self, pool: ConnectionPool, connector: Connector, stream_id: UUID):
        self.pool, self.connector, self.stream_id = pool, connector, stream_id
        self.key = [connector.tenant_id, connector.connector_id, stream_id]

    @contextmanager
    def _tx(self):
        with tenant_tx(self.pool, self.connector.tenant_id) as conn:
            if not conn.execute("update connectors set last_seen_at = now() where connector_id = %s and status = 'active'",
                                [self.connector.connector_id]).rowcount:
                raise Refused("revoked")
            yield conn

    def connect(self, version: str, last_sequence: int) -> int:
        with self._tx() as conn:
            conn.execute("update connectors set version = %s, disconnect_reason = null, disconnected_at = null where connector_id = %s",
                         [version, self.connector.connector_id])
            return conn.execute(
                "insert into streams as s (tenant_id, connector_id, stream_id, catch_to) values (%s, %s, %s, %s)"
                " on conflict (tenant_id, connector_id, stream_id) do update set connected_at = now(), catch_to = excluded.catch_to,"
                " catch_from = case when s.confirmed < s.catch_to then s.catch_from else s.confirmed end returning confirmed",
                [*self.key, last_sequence]).fetchone()[0]

    def alive(self) -> None:
        with self._tx():
            pass

    def outbox(self) -> list[tuple[str, dict]]:
        with self._tx() as conn:
            return commands.outbox(conn, self.connector.connector_id, self.stream_id, datetime.now(timezone.utc))

    def goodbye(self, reason: str) -> None:
        with self._tx() as conn:
            conn.execute("update connectors set disconnect_reason = %s, disconnected_at = now() where connector_id = %s",
                         [reason, self.connector.connector_id])

    def add(self, sequence: int, item: Any) -> tuple[int, Rejection | None]:
        """Stores one event, or counts everything up to a number as lost when item is None. Returns the confirmed number."""
        with self._tx() as conn:
            confirmed = conn.execute("select confirmed from streams where stream_id = %s and connector_id = %s for update",
                                     [self.stream_id, self.connector.connector_id]).fetchone()[0]
            if sequence <= confirmed:
                return confirmed, None
            rejection = item if isinstance(item, Rejection) or item is None else self._insert(conn, item)
            if rejection or item is None:
                conn.execute("insert into event_gaps (tenant_id, connector_id, stream_id, sequence, agent_id) values (%s, %s, %s, %s,"
                             " (select agent_id from agents where agent_id = %s and connector_id = %s))",
                             [*self.key, sequence, rejection and rejection.agent_id, self.connector.connector_id])
            conn.execute("update streams set confirmed = %s where stream_id = %s and connector_id = %s",
                         [sequence, self.stream_id, self.connector.connector_id])
            return sequence, rejection

    def _insert(self, conn: psycopg.Connection, event: Any) -> Rejection | None:
        def no(code, field):
            return Rejection(code, field, event.event_id, event.sequence, event.agent_id)

        row = event.model_dump(mode="json", include=set(COLUMNS))
        values = [Jsonb(row[c]) if c in ("source", "payload") else row.get(c) for c in COLUMNS]
        try:
            with conn.transaction():  # so that a refused event leaves nothing behind
                if event.type == "agent.registered":
                    p = row["payload"]
                    known = conn.execute(
                        "insert into agents as a (tenant_id, agent_id, connector_id, name, platform, project_ref, reports, created_at)"
                        " values (%s, %s, %s, %s, %s, %s, %s, %s) on conflict (tenant_id, agent_id) do update set name = excluded.name,"
                        " platform = coalesce(excluded.platform, a.platform), project_ref = excluded.project_ref, reports = excluded.reports"
                        " where a.connector_id = excluded.connector_id",
                        [self.connector.tenant_id, event.agent_id, self.connector.connector_id, p["name"], event.platform, p["project_ref"],
                         Jsonb(p["reports"]), event.occurred_at]).rowcount
                else:
                    known = event.agent_id is None or conn.execute("select 1 from agents where agent_id = %s and connector_id = %s",
                                                                   [event.agent_id, self.connector.connector_id]).fetchone()
                if not known:
                    return no("unknown_agent", "agent_id")
                inserted = conn.execute(
                    f"insert into events (tenant_id, connector_id, {', '.join(COLUMNS)}) values (%s, %s{', %s' * len(COLUMNS)})"
                    " on conflict (tenant_id, event_id) do nothing", [self.connector.tenant_id, self.connector.connector_id, *values]).rowcount
                if not inserted:
                    raise psycopg.Rollback
                at = datetime.fromisoformat(event.occurred_at)
                if event.type.startswith("command."):
                    commands.apply(conn, event.command_id, event.agent_id, event.type, row["payload"], at, datetime.now(timezone.utc))
                elif event.type in ("turn.started", "turn.ended"):
                    tasks.follow(conn, event, at)
        except (psycopg.DataError, psycopg.IntegrityError):  # it would fail again every time, so it must not be asked for again
            return no("invalid", None)
        return None if inserted else no("id_reused", "event_id")


async def serve(ws: WebSocket, pool: ConnectionPool, connector: Connector | None, test_mode: bool, bell: Bell) -> None:
    """One connection, from the first message to the last."""
    await ws.accept()

    async def reply(kind: str, **payload) -> None:
        await ws.send_text(json.dumps({"schema_version": VERSION, "type": kind, "payload": payload}, default=str))

    try:
        with bell.listen() as rung:
            await _serve(ws, reply, pool, connector, test_mode, rung)
    except Refused as e:
        await reply("connection.refused", code=str(e))
        await ws.close(1008)
    except (psycopg.Error, PoolTimeout) as e:
        log.error("The link was closed because the database failed: %s", type(e).__name__)  # the message could contain data
        await ws.close(1011)  # nothing was confirmed, so the connector sends it again


async def _serve(ws: WebSocket, reply, pool: ConnectionPool, connector: Connector | None, test_mode: bool, rung: asyncio.Event) -> None:
    if connector is None:
        raise Refused("not_allowed")
    if connector.status != "active":
        raise Refused("revoked" if connector.status == "revoked" else "not_allowed")
    if connector.synthetic and not test_mode:
        raise Refused("test_mode_off")

    receiving = ringing = None

    async def receive(seconds: float | None) -> dict | None:
        """The next message, or None when the time is over or the bell rang. The wait goes on in the background, so nothing is lost."""
        nonlocal receiving, ringing
        receiving = receiving or asyncio.ensure_future(ws.receive())
        if ringing is None or ringing.done():
            ringing = asyncio.ensure_future(rung.wait())
        await asyncio.wait({receiving, ringing}, timeout=seconds, return_when=asyncio.FIRST_COMPLETED)
        if not receiving.done():
            return None
        message, receiving = receiving.result(), None
        return message

    async def reject(r: Rejection) -> None:
        await reply("event.rejected", event_id=r.event_id, sequence=r.sequence, code=r.code, field=r.field)

    try:
        first = None
        until = asyncio.get_running_loop().time() + FIRST_MESSAGE_SECONDS
        while first is None and (left := until - asyncio.get_running_loop().time()) > 0:
            rung.clear()
            first = await receive(left)
        if first is None:
            raise Refused("not_allowed")
        if first["type"] == "websocket.disconnect":
            return
        hello = read(first.get("text"), connector, None)
        if isinstance(hello, Rejection) or hello.type != "connector.connected":
            raise Refused("unsupported_version" if isinstance(hello, Rejection) and hello.field == "schema_version" else "not_allowed")
        store = Store(pool, connector, hello.stream_id)
        confirmed = await asyncio.to_thread(store.connect, hello.payload.connector_version, hello.payload.last_sequence)
        await reply("connection.accepted", confirmed_sequence=confirmed, heartbeat_ms=int(HEARTBEAT.total_seconds() * 1000))

        clock = asyncio.get_running_loop().time
        pending: dict[int, Any] = {}  # events and rejections that wait for an earlier number
        newest = asked = confirmed  # the highest number we know of, and the highest we have asked for
        give_up = None  # when the missing number counts as lost
        told = set()  # what this connection has been sent
        rung.set()

        while True:
            # Everything that can be stored now, in order.
            before = confirmed
            while newest > confirmed:
                following = min(pending, default=newest + 1)
                explained = any(getattr(e, "type", None) == "events.lost" and (e.payload.first_lost_sequence or n) <= confirmed + 1
                                for n, e in pending.items())
                if following > confirmed + 1 and not explained:
                    late = give_up is not None and clock() >= give_up
                    if not late and len(pending) < MAX_PENDING:
                        break
                    confirmed, _ = await asyncio.to_thread(store.add, following - 1, None)
                    give_up = None
                    continue
                confirmed, rejection = await asyncio.to_thread(store.add, following, pending.pop(following))
                if rejection:
                    await reject(rejection)
            if confirmed > before:
                await reply("events.confirmed", sequence=confirmed)
            if newest <= confirmed:
                newest, give_up = confirmed, None
            else:
                if give_up is None or confirmed > before:
                    give_up = clock() + GAP_SECONDS
                missing_to = min(pending, default=newest + 1) - 1
                if missing_to > max(asked, confirmed):
                    await reply("events.resend", from_sequence=max(asked, confirmed) + 1, to_sequence=missing_to)
                    asked = missing_to

            if rung.is_set():
                rung.clear()
                for kind, payload in await asyncio.to_thread(store.outbox):
                    if (kind, payload["command_id"]) not in told:
                        told.add((kind, payload["command_id"]))
                        await reply(kind, **payload)

            message = await receive(None if give_up is None else max(0, give_up - clock()))
            if message is None:
                continue
            if message["type"] == "websocket.disconnect":
                return
            item = read(message.get("text"), connector, store.stream_id)
            sequence = getattr(item, "sequence", None)
            if sequence is not None:
                if sequence <= confirmed:
                    await reply("events.confirmed", sequence=confirmed)  # the connector may have missed it
                else:
                    pending.setdefault(sequence, item)
                    newest = max(newest, sequence)
            elif isinstance(item, Rejection):
                await reject(item)
            elif item.type == "heartbeat":
                await asyncio.to_thread(store.alive)
                rung.set()  # looks again now and then, whatever else happens
                newest = max(newest, item.payload.last_sequence)
            elif item.type == "connector.disconnected":
                await asyncio.to_thread(store.goodbye, item.payload.reason)
                await ws.close(1000)
                return
            else:
                await reject(Rejection("invalid", "type", item.event_id))  # a second connector.connected
    finally:
        for waiting in (receiving, ringing):
            if waiting:
                waiting.cancel()
