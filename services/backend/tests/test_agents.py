"""GET /api/v1/agents: what the signed-in member sees, worked out from the stored events."""

import json

import pytest
from conftest import AGENT, REPORTS, connected, message, now_text, registered, turn_started

from puppet_backend.contract import AgentView


@pytest.fixture
def seen(client, sign_in):
    def look(who, client=client):
        sign_in(client, who)
        r = client.get("/api/v1/agents")
        assert r.status_code == 200
        for a in r.json()["agents"]:
            AgentView.model_validate_json(json.dumps(a))  # must follow the contract
        return r.json()["agents"]
    return look


def send(link, token, *events, last=0, confirmed=0):
    with link(token, connected(last=last), confirmed=confirmed) as ws:
        ws.send(*events)
        while ws.reply() != ("events.confirmed", {"sequence": events[-1]["sequence"]}):
            pass


def test_it_needs_a_signed_in_member(client):
    assert client.get("/api/v1/agents").status_code == 401


def test_a_working_agent(link, new_token, seen, two_tenants):
    turn = turn_started(2)
    send(link, new_token(two_tenants[0]), registered(1), turn)
    [a] = seen(two_tenants[0])
    assert (a["agent_id"], a["name"], a["platform"], a["session_id"]) == (AGENT, "Shop", "claude_code", "s1")
    assert (a["state"], a["reason"], a["previous_state"], a["caused_by"]) == ("working", "turn_running", "idle", turn["event_id"])
    assert (a["since"], a["last_evidence_at"], a["task"]) == (turn["occurred_at"], turn["occurred_at"], None)
    assert {c["level"] for c in a["capabilities"].values()} == {"unsupported"} and len(a["capabilities"]) == 8


def test_each_tenant_sees_only_its_own_agents_even_with_the_same_identifiers(link, new_token, seen, new_client, two_tenants):
    a, b = two_tenants
    send(link, new_token(a), registered(1, name="Agent of A"), turn_started(2))
    assert seen(b) == []
    other = new_client()
    send(link, new_token(b), registered(1, name="Agent of B"))
    assert [(x["name"], x["state"]) for x in seen(b, other)] == [("Agent of B", "idle")]
    assert [(x["name"], x["state"]) for x in seen(a)] == [("Agent of A", "working")]


def test_a_connector_that_went_quiet(link, new_token, seen, admin, two_tenants):
    send(link, new_token(two_tenants[0]), registered(1), turn_started(2))
    admin.execute("update connectors set last_seen_at = now() - interval '20 seconds'")
    [a] = seen(two_tenants[0])
    assert (a["state"], a["reason"], a["last_known_state"], a["caused_by"]) == ("unknown", "connector_silent", "working", None)


@pytest.mark.parametrize("how", ["goodbye", "revoked"])
def test_a_connector_that_left_on_purpose(link, new_token, seen, admin, two_tenants, how):
    with link(new_token(two_tenants[0]), connected()) as ws:
        ws.send(registered(1), turn_started(2))
        ws.reply(), ws.reply()
        if how == "goodbye":
            ws.send(message("connector.disconnected", payload={"reason": "shutdown"}))
            assert ws.ws.receive()["type"] == "websocket.close"
        else:
            admin.execute("update connectors set status = 'revoked', revoked_at = now()")
    admin.execute("update connectors set last_seen_at = now() - interval '1 hour'")
    [a] = seen(two_tenants[0])
    assert (a["state"], a["reason"], a["last_known_state"]) == ("unknown", "disconnected", "working")


def test_catching_up_shows_what_we_knew_before(link, new_token, seen, two_tenants):
    token = new_token(two_tenants[0])
    send(link, token, registered(1), turn_started(2))
    end = message("turn.ended", 3, {"outcome": "completed", "error_kind": None, "interrupted_by": None,
                                    "background": {"subagents": 0, "commands": 0, "other": 0}}, session_id="s1")
    with link(token, connected(last=4), confirmed=2) as ws:
        ws.send(end)
        ws.confirmed(3)
        [a] = seen(two_tenants[0])
        assert (a["state"], a["reason"], a["last_known_state"]) == ("unknown", "catching_up", "working")
        ws.send(message("context.compacted", 4, {"trigger": "manual"}, session_id="s1"))
        ws.confirmed(4)
        [a] = seen(two_tenants[0])
        assert (a["state"], a["reason"]) == ("idle", "turn_finished")


def test_a_rejected_event_leaves_a_mark_on_its_agent_until_the_next_turn(link, new_token, seen, two_tenants):
    token, other = new_token(two_tenants[0]), "a9e10000-0000-4000-8000-000000000002"
    send(link, token, registered(1), registered(2, agent_id=other, name="Other"), turn_started(3), turn_started(4, tenant_id="x"))
    marks = lambda: {a["name"]: a["possibly_incomplete"] for a in seen(two_tenants[0])}  # noqa: E731
    assert marks() == {"Shop": True, "Other": False}
    send(link, token, turn_started(5), confirmed=4)
    assert marks() == {"Shop": False, "Other": False}


def test_a_loss_marks_every_agent_of_the_connector(link, new_token, seen, two_tenants):
    lost = message("events.lost", 2, {"reason": "connector_restarted", "first_lost_sequence": None, "lost_count": None}, agent_id=None)
    send(link, new_token(two_tenants[0]), registered(1), lost)
    assert [a["possibly_incomplete"] for a in seen(two_tenants[0])] == [True]


def test_a_new_queue_carries_on_after_the_old_one(link, new_token, seen, two_tenants):
    token, second = new_token(two_tenants[0]), "5c1d7e90-0000-4000-8000-00000000000b"
    send(link, token, registered(1), turn_started(2))
    with link(token, connected(stream_id=second)) as ws:
        ws.send(message("session.ended", 1, {"reason": "user_exit"}, session_id="s1", stream_id=second))
        ws.confirmed(1)
    assert [(a["state"], a["reason"]) for a in seen(two_tenants[0])] == [("ended", "closed_mid_work")]


def test_a_time_from_the_future_does_not_keep_an_agent_alive(link, new_token, seen, admin, two_tenants):
    send(link, new_token(two_tenants[0]), registered(1, reports=REPORTS | {"checks": False}), turn_started(2, occurred_at=now_text(86400)))
    [a] = seen(two_tenants[0])
    assert a["last_evidence_at"] < now_text(60)
