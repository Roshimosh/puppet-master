"""Hooks in, states out: the connector with the real backend and a real PostgreSQL."""

import hashlib
import json
import secrets
import socket
import threading
import time
import uuid
from contextlib import contextmanager
from types import SimpleNamespace

import psycopg
import pytest
from conftest import KEY, ROOT, hook, use
from helpers import held
from httpx2 import Client
from psycopg_pool import ConnectionPool
from test_hooks import post, settle

from puppet_backend.__main__ import local_owner, server
from puppet_backend.app import create_app
from puppet_backend.cluster import Cluster
from puppet_backend.migrate import migrate
from puppet_backend.signin import SignIn
from puppet_connector.connector import Connector
from puppet_connector.link import check_address
from puppet_connector.store import Store


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="module")
def database(tmp_path_factory):
    c = Cluster(tmp_path_factory.mktemp("pg") / "data", free_port())
    c.start()
    migrate(c.admin_dsn, c.app_password)
    yield c
    c.stop()


@pytest.fixture
def backend(database):
    """Can be started and stopped, always at the same address."""
    port, signin, token = free_port(), SignIn(), secrets.token_urlsafe(32)
    who = local_owner(database.admin_dsn)
    with psycopg.connect(database.admin_dsn, autocommit=True) as admin:
        admin.execute("truncate connectors cascade")
        admin.execute("insert into connectors (tenant_id, label, token_hash) values (%s, 'x', %s)", [who.tenant_id, hashlib.sha256(token.encode()).digest()])
        with ConnectionPool(database.app_dsn, min_size=1, max_size=3, open=True) as pool:
            running = []

            def start():
                s = server(create_app(pool, f"http://127.0.0.1:{port}", signin), port)
                t = threading.Thread(target=s.run)
                t.start()
                running.append((s, t))
                until(lambda: s.started)

            def stop():
                s, t = running.pop()
                s.should_exit = True
                t.join()

            @contextmanager
            def browser():
                with Client(base_url=f"http://127.0.0.1:{port}", headers={"origin": f"http://127.0.0.1:{port}"}) as c:
                    c.get("/signin", params={"code": signin.new_code(*who)})
                    yield c

            def agents():
                with browser() as c:
                    return c.get("/api/v1/agents").json()["agents"]

            def request(kind, **payload):
                with browser() as c:
                    r = c.post("/api/v1/commands", json={"schema_version": "1.0", "type": kind, "payload": payload})
                    assert r.status_code == 200, r.text
                    return r.json()["payload"]

            def ask(kind, payload=None, session="s1"):
                """Sends a command and returns its identifier."""
                return request("command.send", command_id=str(uuid.uuid4()), type=kind, agent_id=agents()[0]["agent_id"], session_id=session,
                               payload=payload or {})["command_id"]

            def result(command_id):
                with browser() as c:
                    found = c.get(f"/api/v1/agents/{agents()[0]['agent_id']}/commands").json()["commands"]
                return next((v["command"]["status"], v["command"]["reason"]) for v in found if v["command"]["command_id"] == command_id)

            start()
            yield SimpleNamespace(start=start, stop=stop, agents=agents, request=request, ask=ask, result=result, admin=admin, token=token, url=f"ws://127.0.0.1:{port}")
            if running:
                stop()


def until(true, seconds=15):
    end = time.monotonic() + seconds
    while not true():
        assert time.monotonic() < end, "it did not happen in time"
        time.sleep(0.05)


@pytest.fixture
def connector(backend, tmp_path):
    store = Store(tmp_path / "queue.db")
    store.share(ROOT, "Shop")
    c = Connector(store, KEY, "h" * 43, backend.url, backend.token, port=0, list_sessions=lambda: [])
    c.start()
    yield c
    c.stop()
    store.close()


def send(connector, *hooks):
    for h in hooks:
        assert post(connector.server, json.dumps(h).encode(), token="h" * 43) == (200, b"{}")
    settle(connector.server)


def state(backend):
    return [(a["name"], a["state"], a["reason"]) for a in backend.agents()]


def test_a_session_from_start_to_end_without_its_content(backend, connector, tmp_path):
    steps = [
        ([hook("SessionStart", source="startup")], ("idle", "session_open")),
        ([hook("UserPromptSubmit", prompt="hunter2")], ("working", "turn_running")),
        ([use("PreToolUse"), {**use("PermissionRequest"), "tool_use_id": None}], ("waiting", "permission")),
        ([use("PostToolUse", tool_response={"stdout": "hunter2"})], ("working", "turn_running")),
        ([hook("Stop", last_assistant_message="hunter2", background_tasks=[])], ("idle", "turn_finished")),
        ([hook("SessionEnd", reason="other")], ("ended", "closed")),
    ]
    for hooks, expected in steps:
        send(connector, *hooks)
        until(lambda: state(backend) == [("Shop", *expected)])
    stored = json.dumps(backend.admin.execute("select row_to_json(e)::text from events e").fetchall())
    for secret in ("hunter2", json.dumps(ROOT)[1:-1]):
        assert secret not in stored
    assert "s1" in stored
    for file in tmp_path.iterdir():
        assert b"hunter2" not in file.read_bytes(), file.name
    until(lambda: connector.store.after(0) == [])


def test_nothing_is_lost_while_the_backend_is_away(backend, connector):
    send(connector, hook("SessionStart", source="startup"))
    until(lambda: state(backend) == [("Shop", "idle", "session_open")] and connector.store.after(0) == [])
    backend.stop()
    started = time.monotonic()
    send(connector, hook("UserPromptSubmit"), use("PreToolUse"))
    assert time.monotonic() - started < 2 and len(connector.store.after(0)) == 2
    backend.start()
    until(lambda: state(backend) == [("Shop", "working", "turn_running")])
    assert backend.agents()[0]["possibly_incomplete"] is False


def test_leaving_on_purpose_is_not_a_fault(backend, connector):
    send(connector, hook("SessionStart", source="startup"))
    until(lambda: state(backend) == [("Shop", "idle", "session_open")])
    connector.stop()
    until(lambda: state(backend) == [("Shop", "unknown", "disconnected")])


def test_a_revoked_connector_deletes_what_it_kept(backend, connector):
    send(connector, hook("SessionStart", source="startup"))
    until(lambda: state(backend) != [])
    backend.admin.execute("update connectors set status = 'revoked', revoked_at = now()")
    send(connector, hook("UserPromptSubmit"))
    until(lambda: connector.link.refused == "revoked")
    settle(connector.server)
    assert connector.store.agents() == [] and connector.store.after(0) == []
    send(connector, hook("Stop"))
    assert connector.store.after(0) == []


def test_a_backend_that_forgot_us_learns_the_agents_again(backend, connector):
    send(connector, hook("SessionStart", source="startup"))
    until(lambda: connector.store.confirmed == 2)
    backend.stop()
    backend.admin.execute("truncate streams, agents cascade")
    backend.start()
    until(lambda: [a[0] for a in state(backend)] == ["Shop"])


def test_every_command_that_is_offered_really_works(backend, connector):
    DONE, tried = ("succeeded", None), set()

    def ask(kind, payload=None, session="s1", acknowledged=True):
        tried.add(kind)
        command_id = backend.ask(kind, payload, session)
        if acknowledged:
            until(lambda: backend.result(command_id)[0] != "pending")
        return command_id

    def answer(h):
        return held(connector, h).result()

    send(connector, hook("SessionStart", source="startup"), hook("UserPromptSubmit"))
    until(lambda: state(backend) == [("Shop", "working", "turn_running")])

    pause = ask("pause")
    call = held(connector, use("PreToolUse"))
    until(lambda: backend.agents()[0]["pause"] == "holding" and state(backend) == [("Shop", "held", "hold")])
    resume = ask("resume")
    assert call.result() == {}
    until(lambda: (backend.result(pause), backend.result(resume)) == (DONE, DONE))

    message = ask("message.send", {"text": "The database is back.", "remember": False})
    [event] = backend.admin.execute("select event_id::text from events where type = 'tool.requested'").fetchone()
    correction = ask("feedback.corrective", {"gesture": "bat", "text": None, "about": {"event_id": event}, "remember": False})
    praise = ask("feedback.positive", {"gesture": "gold_star", "text": "Good.", "about": None, "remember": False})
    text = answer(use("PostToolUse", tool_response={}))["hookSpecificOutput"]["additionalContext"]
    assert "The database is back." in text and "marks this step as wrong: git push" in text and "Good." not in text
    answer(hook("PostToolBatch"))
    until(lambda: [backend.result(c) for c in (message, correction, praise)] == [DONE] * 3)

    first = ask("task.assign", {"title": "First", "text": "", "check_kind": None, "depends_on": []}, None)
    second = ask("task.assign", {"title": "Second", "text": "", "check_kind": None, "depends_on": [first]}, None, acknowledged=False)
    assert "First" in str(answer(hook("Stop", background_tasks=[])))
    answer(hook("Stop", background_tasks=[]))
    until(lambda: backend.result(first) == DONE and state(backend) == [("Shop", "idle", "waiting_dependency")])
    until(lambda: backend.request("task.accept", task_id=first)["task"]["title"] == "Second")
    until(lambda: backend.result(second) == ("acknowledged", "waiting_for_agent"))

    answer(hook("UserPromptSubmit", prompt_id="p2"))
    until(lambda: state(backend) == [("Shop", "working", "turn_running")])
    cancel = ask("cancel", {"confirmed": True})
    assert answer(use("PreToolUse", "c2", prompt_id="p2"))["continue"] is False
    until(lambda: backend.result(cancel) == DONE and state(backend) == [("Shop", "idle", "cancelled")])

    disconnect = ask("disconnect", session=None)
    until(lambda: backend.result(disconnect) == DONE and state(backend) == [("Shop", "unknown", "disconnected")])
    offered = backend.agents()[0]["capabilities"]
    assert tried == {c for c, v in offered.items() if v["level"] != "unsupported"} == set(offered)


@pytest.mark.parametrize("url,fine", [("ws://127.0.0.1:8765", True), ("wss://example.com", True), ("ws://example.com", False), ("ws://localhost.example.com", False),
                                      ("http://127.0.0.1", False)])
def test_an_unencrypted_link_stays_on_this_computer(url, fine):
    if fine:
        check_address(url)
    else:
        with pytest.raises(ValueError):
            check_address(url)
