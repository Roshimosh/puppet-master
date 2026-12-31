"""A connector without a backend, whose hooks are called through its real address."""

import json
import threading
import time
import uuid
from types import SimpleNamespace

import pytest
from conftest import KEY, ROOT, queued
from test_hooks import post

from puppet_connector import connector, desk, hooks
from puppet_connector.connector import Connector
from puppet_connector.store import Store, time_text

DENIED = ("PreToolUse", "deny")


def until(true, seconds=5):
    end = time.monotonic() + seconds
    while not true():
        assert time.monotonic() < end, "it did not happen in time"
        time.sleep(0.02)


@pytest.fixture
def make_office(tmp_path, clock, monkeypatch):
    """The connector reads the time from the clock, so nothing here depends on how fast the computer is."""
    for part in (connector, desk, hooks):
        monkeypatch.setattr(part, "time", SimpleNamespace(time=lambda: clock.now, sleep=time.sleep))
    made = []

    def make(share=True, **more):
        for c in made:  # one at a time, as on a computer
            c.stop()
        store = Store(tmp_path / "queue.db")
        if share:
            store.share(ROOT, "Shop")
        c = Connector(store, KEY, "h" * 43, "ws://127.0.0.1:9", "t", 0, list_sessions=lambda: [], **more)
        c.server.start()
        made.append(c)
        c.clock = clock
        return c
    yield make
    for c in made:
        c.stop()
        c.store.close()


@pytest.fixture
def office(make_office):
    return make_office()


def send(o, *hooks):
    """Calls the address for each hook and returns the answers."""
    answers = []
    for h in hooks:
        status, body = post(o.server, json.dumps(h).encode(), token="h" * 43, path="/hold" if h["hook_event_name"] == "PreToolUse" else "/hook")
        assert status == 200
        answers.append(json.loads(body))
    o.server.jobs.join()
    return answers


class held(threading.Thread):
    """A hook whose answer may take a while."""

    def __init__(self, o, h):
        super().__init__(daemon=True)
        self.answer, self._office, self._hook = None, o, h
        self.start()

    def run(self):
        self.answer = json.loads(post(self._office.server, json.dumps(self._hook).encode(), token="h" * 43, path="/hold")[1])

    def result(self, seconds=5):
        self.join(seconds)
        assert self.answer is not None, "it is still held"
        return self.answer


def command(o, kind, payload=None, session="s1", seconds=60, command_id=None, agent_id=None):
    """The backend sends a command, or withdraws one when kind is None."""
    command_id = command_id or str(uuid.uuid4())
    if kind is None:
        o.command("command.withdraw", {"command_id": command_id})
    else:
        now = o.clock.now
        o.command("command.send", {"command_id": command_id, "type": kind, "agent_id": agent_id or o.store.agents()[0][0], "session_id": session,
                                   "issued_at": time_text(now), "expires_at": time_text(now + seconds), "payload": payload or {}})
    o.server.jobs.join()
    o.server.jobs.join()
    return command_id


def finished(o):
    """The result of each command so far."""
    o.server.jobs.join()
    return {e["command_id"]: (e["payload"]["status"], e["payload"]["reason"]) for e in queued(o.store) if e["type"] == "command.finished"}


def outcome(o, command_id):
    return finished(o)[command_id]
