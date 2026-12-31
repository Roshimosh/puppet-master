"""What the connector keeps on disk: the queue of reduced events, and which session belongs to which agent.

Only events that are already reduced may come here (docs/assessment/10, step 6). The text of a command is kept until the command is over.
"""

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

MAX_BYTES = 50 * 1024 * 1024
MAX_SECONDS = 24 * 60 * 60
SCHEMA = """
create table if not exists meta (name text primary key, value);
create table if not exists queue (sequence integer primary key, at real not null, body text not null);
create table if not exists projects (folder text primary key, label text not null);
create table if not exists agents (agent_id text primary key, folder text not null references projects, name text not null);
create table if not exists sessions (session_id text primary key, agent_id text not null references agents, open integer not null,
                                     reason text, changed_at real not null);
create table if not exists disconnected (agent_id text primary key);
create table if not exists commands (command_id text primary key, kind text not null, agent_id text not null, session_id text, payload text,
                                     expires real not null, stage text not null, received_at real not null);
"""
KEEP_COMMANDS = 7 * 24 * 60 * 60  # so that a repeat is recognised long after every expiry


def time_text(at: float) -> str:
    return datetime.fromtimestamp(at, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class Store:
    def __init__(self, path: Path):
        self._lock = threading.RLock()
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._db.execute("pragma journal_mode = wal")
        self._db.executescript(SCHEMA)
        self._db.execute("insert or ignore into meta values ('stream_id', ?), ('confirmed', 0)", [str(uuid.uuid4())])
        self.stream_id = self._one("select value from meta where name = 'stream_id'")
        self.confirmed = self._one("select value from meta where name = 'confirmed'")
        self.last = self._one("select max(sequence) from queue") or self.confirmed
        self.on_add = lambda: None  # told after each new event

    def close(self) -> None:
        self._db.close()

    def _one(self, sql: str, values=()):
        with self._lock:
            row = self._db.execute(sql, values).fetchone()
        return row and row[0]

    # The queue

    @property
    def first(self) -> int:
        """The oldest number that can still be sent."""
        return self._one("select min(sequence) from queue") or self.last + 1

    def add(self, kind: str, payload: dict, at: float, *, agent_id: str | None = None, evidence: str = "observed",
            mechanism: str = "connector", name: str = "connector", **ids) -> int:
        with self._lock:
            body = self._body(self.last + 1, kind, payload, at, agent_id, evidence, mechanism, name, ids)
            self._db.execute("insert into queue values (?, ?, ?)", [self.last + 1, at, body])
            self.last += 1
        self.on_add()
        return self.last

    def _body(self, sequence, kind, payload, at, agent_id, evidence, mechanism, name, ids) -> str:
        about = {"agent_id": agent_id, "platform": agent_id and "claude_code", **ids}
        return json.dumps({"schema_version": "1.0", "event_id": str(uuid.uuid4()), "type": kind, "stream_id": self.stream_id, "sequence": sequence,
                           "occurred_at": time_text(at), "time_source": "connector", "evidence": evidence,
                           "source": {"mechanism": mechanism, "name": name}, "synthetic": False,
                           **{k: v for k, v in about.items() if v is not None}, "payload": payload})

    def after(self, sequence: int, limit: int = 1000) -> list[tuple[int, str]]:
        with self._lock:
            return self._db.execute("select sequence, body from queue where sequence > ? order by sequence limit ?", [sequence, limit]).fetchall()

    def confirm(self, sequence: int) -> None:
        with self._lock:
            self.confirmed = max(self.confirmed, min(sequence, self.last))
            self._db.execute("update meta set value = ? where name = 'confirmed'", [self.confirmed])
            self._db.execute("delete from queue where sequence <= ?", [self.confirmed])

    def trim(self, now: float, max_bytes: int = MAX_BYTES) -> None:
        """Drops the oldest events of a queue that is too large or too old, and leaves one event that says so."""
        with self._lock:
            rows = self._db.execute("select sequence, at, length(cast(body as blob)) from queue order by sequence desc").fetchall()
            room = max_bytes * 0.9 if sum(size for *_, size in rows) > max_bytes else float("inf")
            for last, at, size in rows:
                room -= size
                if room < 0 or at < now - MAX_SECONDS:
                    break
            else:
                return
            oldest = json.loads(self._one("select body from queue order by sequence limit 1"))
            first = oldest["type"] == "events.lost" and oldest["payload"]["first_lost_sequence"] or oldest["sequence"]
            payload = {"reason": "buffer_full", "first_lost_sequence": first, "lost_count": last - first + 1}
            self._db.execute("begin")
            self._db.execute("delete from queue where sequence <= ?", [last])
            self._db.execute("insert into queue values (?, ?, ?)", [last, now, self._body(last, "events.lost", payload, now, None, "observed", "connector", "connector", {})])
            self._db.execute("commit")

    def forget(self) -> None:
        """After the credential was revoked nothing that was collected may stay."""
        with self._lock:
            for table in ("queue", "sessions", "agents", "disconnected", "commands"):
                self._db.execute(f"delete from {table}")
            self._db.execute("vacuum")

    # Commands that are being carried out

    def add_command(self, command_id: str, kind: str, agent_id: str, session_id: str | None, payload: dict, expires: float, now: float) -> bool:
        """False when it is known already."""
        with self._lock:
            self._db.execute("delete from commands where received_at < ? and stage = 'done'", [now - KEEP_COMMANDS])
            return self._db.execute("insert or ignore into commands values (?, ?, ?, ?, ?, ?, 'waiting', ?)",
                                    [command_id, kind, agent_id, session_id, json.dumps(payload), expires, now]).rowcount == 1

    def set_command(self, command_id: str, stage: str) -> None:
        self._one("update commands set stage = ?1, payload = case when ?1 = 'done' then null else payload end where command_id = ?2", [stage, command_id])

    def commands(self) -> list[tuple]:
        """The ones that are not over, in the order in which they came."""
        with self._lock:
            rows = self._db.execute("select command_id, kind, agent_id, session_id, payload, expires, stage from commands where stage <> 'done' order by rowid").fetchall()
        return [(*r[:4], json.loads(r[4] or "{}"), *r[5:]) for r in rows]

    # Who is who

    def share(self, folder: str, label: str) -> None:
        """Also brings back the agents of this folder that the user disconnected."""
        self._one("delete from disconnected where agent_id in (select agent_id from agents where folder = ?)", [folder])
        self._one("insert into projects values (?, ?) on conflict (folder) do update set label = excluded.label", [folder, label])

    def projects(self) -> list[tuple[str, str]]:
        with self._lock:
            return self._db.execute("select folder, label from projects").fetchall()

    def agents(self) -> list[tuple[str, str, str]]:
        with self._lock:
            return self._db.execute("select agent_id, folder, name from agents order by rowid").fetchall()

    def disconnect(self, agent_id: str) -> None:
        self._one("insert or ignore into disconnected values (?)", [agent_id])

    def disconnected(self, agent_id: str) -> bool:
        return self._one("select 1 from disconnected where agent_id = ?", [agent_id]) is not None

    def add_agent(self, folder: str, name: str) -> str:
        agent_id = str(uuid.uuid4())
        self._one("insert into agents values (?, ?, ?)", [agent_id, folder, name])
        return agent_id

    def sessions(self) -> dict[str, tuple[str, bool, str | None, float]]:
        """agent, whether it is open, why it ended and when that changed, for each session"""
        with self._lock:
            return {s: (a, bool(o), r, t) for s, a, o, r, t in self._db.execute("select * from sessions order by changed_at")}

    def set_session(self, session_id: str, agent_id: str, open: bool, at: float, reason: str | None = None) -> None:
        self._one("insert into sessions values (?, ?, ?, ?, ?) on conflict (session_id) do update set agent_id = excluded.agent_id,"
                  " open = excluded.open, reason = excluded.reason, changed_at = excluded.changed_at", [session_id, agent_id, open, reason, at])
