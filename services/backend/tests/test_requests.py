"""What a signed-in member may ask of an agent, and what is answered (docs/assessment/06, sections 5 and 6)."""

import json
import uuid

import pytest
from conftest import AGENT, REPORTS, connected, message, now_text, registered, turn_started

from puppet_backend.contract import parse_update

IDLE = {"outcome": "completed", "error_kind": None, "interrupted_by": None, "background": {"subagents": 0, "commands": 0, "other": 0}}
OTHER = "a9e10000-0000-4000-8000-000000000002"
FEEDBACK = {"gesture": "bat", "text": "Use the helper.", "about": None, "remember": False}


@pytest.fixture
def agent(link, new_token, two_tenants):
    """agent(...) sends events for an agent whose connector can carry commands. It is working when nothing else is given."""
    token, sent = new_token(two_tenants[0]), []

    def send(*events, version="0.2.0"):
        first = connected(last=len(sent), version=version)
        with link(token, first, confirmed=len(sent)) as ws:
            ws.send(*events)
            sent.extend(events)
            while (r := ws.reply()) != ("events.confirmed", {"sequence": len(sent)}):
                assert r[0] != "event.rejected", r
    return send


@pytest.fixture
def ask(client, sign_in, two_tenants):
    sign_in(client, two_tenants[0])

    def ask(kind, payload=None, client=client, http=None, request="command.send", **fields):
        body = {"command_id": str(uuid.uuid4()), "type": kind, "agent_id": AGENT, "session_id": "s1", "payload": payload or {}} if request == "command.send" else {}
        r = client.post("/api/v1/commands", content=json.dumps({"schema_version": "1.0", "type": request, "payload": body | fields}), headers={"origin": "http://127.0.0.1:8765"})
        m = r.json()
        parse_update(json.dumps(m | {"rev": 1, "sent_at": now_text(), "synthetic": False}))  # must follow the contract
        assert (r.status_code == 200) == (m["type"] == "command.updated") and http in (None, r.status_code)
        return m["payload"]
    return ask


def result(view):
    return view["status"], view["reason"]


def text(words="The staging database is back."):
    return {"text": words, "remember": False}


def minutes(view):
    from datetime import datetime
    return round((datetime.fromisoformat(view["expires_at"]) - datetime.fromisoformat(view["issued_at"])).total_seconds() / 60, 2)


def test_a_command_is_recorded_as_pending(agent, ask, client):
    agent(registered(1), turn_started(2))
    v = ask("feedback.corrective", FEEDBACK, http=200)
    assert (v["type"], v["gesture"], v["agent_id"], v["session_id"], *result(v), minutes(v)) == ("feedback.corrective", "bat", AGENT, "s1", "pending", None, 10)
    r = client.get(f"/api/v1/agents/{AGENT}/commands")
    assert r.json() == {"commands": [{"command": v, "payload": FEEDBACK}]}


@pytest.mark.parametrize("kind,payload,expected,limit", [
    ("message.send", text(), ("pending", "waiting_for_agent"), 24 * 60),
    ("feedback.corrective", FEEDBACK, ("pending", "waiting_for_agent"), 24 * 60),
    ("feedback.corrective", FEEDBACK | {"text": None}, ("failed", "nothing_to_deliver"), None),
    ("feedback.positive", FEEDBACK | {"text": None}, ("succeeded", None), None),
    ("task.assign", {"title": "Fix it", "text": "", "check_kind": None, "depends_on": []}, ("pending", "waiting_for_agent"), 24 * 60),
    ("pause", {}, ("failed", "nothing_to_hold"), None),
    ("resume", {}, ("failed", "not_held"), None),
    ("cancel", {"confirmed": True}, ("failed", "nothing_running"), None),
    ("disconnect", {}, ("pending", None), 0.25),
])
def test_an_idle_agent(agent, ask, kind, payload, expected, limit):
    agent(registered(1), turn_started(2), message("turn.ended", 3, IDLE, session_id="s1"))
    v = ask(kind, payload)
    assert result(v) == expected and (limit is None or minutes(v) == limit)
    if kind == "feedback.positive":  # saved, and the agent was not told
        assert (v["delivered_at"], v["handed_over_at"], v["confirmed_by"]) == (None, None, None)


@pytest.mark.parametrize("kind,payload,limit", [("message.send", text(), 10), ("pause", {}, 10), ("cancel", {"confirmed": True}, 10)])
def test_a_working_agent(agent, ask, kind, payload, limit):
    agent(registered(1), turn_started(2))
    v = ask(kind, payload)
    assert (*result(v), minutes(v)) == ("pending", None, limit)


def test_pause_twice_and_resume(agent, ask, client):
    agent(registered(1), turn_started(2))
    assert result(ask("pause")) == ("pending", None)
    assert client.get("/api/v1/agents").json()["agents"][0]["pause"] == "requested"
    assert result(ask("pause")) == ("failed", "already_held")
    assert (result(v := ask("resume")), minutes(v)) == (("pending", None), 0.25)
    agent(message("hold.engaged", 3, {"ends_at": now_text(540)}, session_id="s1"))
    assert client.get("/api/v1/agents").json()["agents"][0]["pause"] == "holding"
    assert result(ask("pause")) == ("failed", "already_held")


def test_a_silent_connector_leaves_the_command_waiting(agent, ask, admin):
    agent(registered(1), turn_started(2))
    admin.execute("update connectors set last_seen_at = now() - interval '1 minute'")
    assert result(ask("pause")) == ("pending", None)


def test_there_is_nothing_to_wait_for(agent, ask):
    task = {"title": "Fix it", "text": "", "check_kind": None, "depends_on": []}
    agent(registered(1), turn_started(2), message("session.ended", 3, {"reason": "user_exit"}, session_id="s1"))
    assert result(ask("message.send", text())) == ("failed", "session_ended")
    assert result(ask("message.send", text(), session_id="s0")) == ("failed", "session_changed")
    assert result(ask("task.assign", task, session_id=None))[0] == "pending"  # homework waits for the next session


def test_a_disconnected_agent_gets_nothing(agent, ask, admin):
    agent(registered(1), turn_started(2))
    admin.execute("update connectors set status = 'revoked', revoked_at = now()")
    assert result(ask("disconnect", session_id=None)) == result(ask("message.send", text())) == ("failed", "disconnected")
    assert result(ask("feedback.positive", FEEDBACK, session_id=None)) == ("succeeded", None)


def test_a_connector_that_only_watches(agent, ask):
    agent(registered(1), turn_started(2), version="0.1.0")
    assert result(ask("pause")) == ("unsupported", "not_supported")
    assert result(ask("feedback.positive", FEEDBACK)) == ("succeeded", None)


def test_sending_twice_records_once(agent, ask, admin):
    agent(registered(1), turn_started(2))
    c = str(uuid.uuid4())
    first = ask("message.send", text(), command_id=c)
    assert ask("message.send", text(), command_id=c) == first
    r = ask("message.send", text("Something else"), command_id=c, http=409)
    assert (r["code"], r["field"], r["command_id"], r["can_retry"]) == ("id_conflict", "command_id", c, False)
    assert admin.execute("select count(*) from commands").fetchone()[0] == 1


@pytest.mark.parametrize("kind,payload,fields,code,field", [
    ("message.send", {"text": "", "remember": False}, {}, "invalid_request", "payload.text"),
    ("message.send", text("hunter2" * 300), {}, "too_large", "payload.text"),
    ("message.send", text() | {"tenant_id": "x"}, {}, "invalid_request", "payload.tenant_id"),
    ("message.send", {"text": "x", "remember": True}, {}, "not_allowed", "payload.remember"),
    ("message.send", text(), {"session_id": None}, "invalid_request", "session_id"),
    ("message.send", text(), {"agent_id": OTHER}, "unknown_agent", "agent_id"),
    ("message.send", text(), {"command_id": "hunter2"}, "invalid_request", "command_id"),
    ("hunter2", {}, {}, "invalid_request", "type"),
    ("cancel", {"confirmed": False}, {}, "invalid_request", "payload.confirmed"),
    ("feedback.corrective", FEEDBACK | {"gesture": "Hunter2!"}, {}, "invalid_request", "payload.gesture"),
    ("feedback.positive", FEEDBACK | {"about": {"event_id": str(uuid.uuid4())}}, {}, "invalid_request", "payload.about"),
    ("feedback.positive", FEEDBACK | {"about": {"signal_id": str(uuid.uuid4())}}, {}, "invalid_request", "payload.about"),
])
def test_what_is_rejected(agent, ask, admin, kind, payload, fields, code, field):
    agent(registered(1), turn_started(2))
    r = ask(kind, payload, **fields)
    assert (r["code"], r["field"]) == (code, field) and "hunter2" not in json.dumps(r).lower()
    assert admin.execute("select count(*) from commands").fetchone()[0] == 0
    assert admin.execute("select action, outcome from audit").fetchall() == ([("cancel", "rejected")] if kind == "cancel" else [])


def test_about_must_belong_to_this_agent(agent, ask):
    call = message("tool.requested", 4, {"tool_name": "Bash", "tool_kind": "execute", "targets": [], "input_digest": "k1:1", "summary": "git push", "effects": [],
                                         "check_kind": None, "rule_hits": [], "message_to_agent_id": None, "time_limit_ms": None}, session_id="s1", tool_call_id="c1")
    agent(registered(1), registered(2, agent_id=OTHER), turn_started(3), call)
    about = FEEDBACK | {"about": {"event_id": call["event_id"]}, "text": None}
    assert result(ask("feedback.corrective", about))[0] == "pending"
    assert ask("feedback.corrective", about, agent_id=OTHER, session_id="s1")["code"] == "invalid_request"


def test_broken_requests(ask, client, agent):
    agent(registered(1))
    post = lambda body: client.post("/api/v1/commands", content=body, headers={"origin": "http://127.0.0.1:8765"})  # noqa: E731
    for body in (b"", b"\xff", b"[]", b'{"schema_version":"1.0"}', b"[" * 100_000):
        assert post(body).json()["payload"]["code"] in ("invalid_request", "too_large")
    r = post(json.dumps({"schema_version": "2.0", "type": "command.send", "payload": {}}))
    assert (r.status_code, r.json()["payload"]["code"]) == (400, "unsupported_version")


def test_who_may_ask(agent, ask, client, new_client, sign_in, admin, two_tenants):
    agent(registered(1), turn_started(2))
    assert new_client().post("/api/v1/commands", content="{}", headers={"origin": "http://127.0.0.1:8765"}).status_code == 401
    assert client.post("/api/v1/commands", content="{}").status_code == 403  # no Origin
    other = new_client()
    sign_in(other, two_tenants[1])
    assert ask("pause", client=other)["code"] == "unknown_agent"
    assert other.get(f"/api/v1/agents/{AGENT}/commands").status_code == 404
    admin.execute("update memberships set role = 'viewer' where tenant_id = %s", [two_tenants[0].tenant_id])
    assert ask("message.send", text(), http=403)["code"] == "not_allowed"
    assert ask("cancel", {"confirmed": True})["code"] == "not_allowed"
    assert client.get(f"/api/v1/agents/{AGENT}/commands").json() == {"commands": []}
    assert admin.execute("select action, outcome, actor_id from audit").fetchall() == [("cancel", "rejected", str(two_tenants[0].user_id))]


def test_withdrawing(agent, ask, admin):
    agent(registered(1), turn_started(2))
    withdraw = lambda c: ask(None, request="command.withdraw", command_id=c)  # noqa: E731
    c = ask("message.send", text())["command_id"]
    assert [result(withdraw(c)) for _ in range(2)] == [("failed", "withdrawn")] * 2
    assert withdraw(ask("feedback.positive", FEEDBACK)["command_id"])["code"] == "too_late"
    c = ask("message.send", text())["command_id"]
    admin.execute("update commands set handed_over_at = now() where command_id = %s", [c])
    assert withdraw(c)["code"] == "too_late"
    c = ask("message.send", text())["command_id"]
    admin.execute("update commands set sent_to = gen_random_uuid() where command_id = %s", [c])
    assert result(withdraw(c)) == ("pending", None)  # the connector has to say whether it was in time
    r = withdraw(str(uuid.uuid4()))
    assert (r["code"], r["field"]) == ("invalid_request", "command_id")


def test_the_user_says_whether_it_helped(agent, ask, admin):
    agent(registered(1), turn_started(2))
    c = ask("message.send", text())["command_id"]
    mark = lambda: ask(None, request="command.mark_effect", command_id=c, verdict="yes")  # noqa: E731
    assert mark()["code"] == "not_allowed"  # it was not delivered
    admin.execute("update commands set status = 'acknowledged'")
    admin.execute("update commands set status = 'succeeded', finished_at = now(), delivered_at = now()")
    v = mark()
    assert (v["status"], v["acted_on"]) == ("succeeded", "yes")
