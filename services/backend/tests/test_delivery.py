"""How a command reaches the connector over the link, and how its answers come back (docs/assessment/06, sections 2 and 6)."""

import uuid

import pytest
from conftest import AGENT, connected, message, registered, turn_started

SECOND = "5c1d7e90-0000-4000-8000-00000000000b"
TEXT = {"text": "The staging database is back.", "remember": False}


@pytest.fixture
def token(new_token, two_tenants):
    return new_token(two_tenants[0])


@pytest.fixture
def online(link, token):
    """online(confirmed) connects a connector that can carry commands."""
    return lambda confirmed=0, token=token, **fields: link(token, connected(last=confirmed, version="0.2.0", **fields), confirmed)


def answer(kind, sequence, command_id, payload=None, **fields):
    return message(f"command.{kind}", sequence, payload, session_id="s1", command_id=command_id, **fields)


def done(sequence, command_id, status="succeeded", reason=None):
    return answer("finished", sequence, command_id, {"status": status, "reason": reason, "confirmed_by": "connector"})


def quiet(ws, sequence):
    """Nothing but the confirmation comes. A heartbeat makes the backend look for commands."""
    ws.send(message("heartbeat", payload={"last_sequence": sequence - 1}), message("context.compacted", sequence, {"trigger": "manual"}, session_id="s1"))
    ws.confirmed(sequence)


def test_a_command_goes_out_at_once_and_its_answers_come_back(online, ask, client):
    with online() as ws:
        ws.send(registered(1), turn_started(2))
        ws.confirmed(1), ws.confirmed(2)
        v = ask("message.send", TEXT)
        kind, p = ws.reply()
        assert (kind, p) == ("command.send", {"command_id": v["command_id"], "type": "message.send", "agent_id": AGENT, "session_id": "s1",
                                              "issued_at": v["issued_at"], "expires_at": v["expires_at"], "payload": TEXT})
        ws.send(answer("acknowledged", 3, v["command_id"]), answer("handed_over", 4, v["command_id"], {"route": "after_tool"}), done(5, v["command_id"]))
        while ws.reply() != ("events.confirmed", {"sequence": 5}):
            pass
        quiet(ws, 6)
    [c] = client.get(f"/api/v1/agents/{AGENT}/commands").json()["commands"]
    c = c["command"]
    assert (c["status"], c["confirmed_by"]) == ("succeeded", "connector") and c["acknowledged_at"] and c["handed_over_at"] and c["delivered_at"]


def test_commands_wait_for_the_connector_and_keep_their_order(online, ask):
    with online() as ws:
        ws.send(registered(1), turn_started(2))
        ws.confirmed(1), ws.confirmed(2)
    sent = [ask("message.send", TEXT | {"text": str(n)})["command_id"] for n in range(3)]
    with online(2) as ws:
        assert [ws.reply()[1]["command_id"] for _ in sent] == sent


def test_an_unanswered_command_is_sent_again_and_an_acknowledged_one_is_not(online, ask):
    with online() as ws:
        ws.send(registered(1), turn_started(2))
        ws.confirmed(1), ws.confirmed(2)
        first, second = (ask("message.send", TEXT)["command_id"] for _ in range(2))
        assert {ws.reply()[1]["command_id"] for _ in range(2)} == {first, second}
        ws.send(answer("acknowledged", 3, first))
        ws.confirmed(3)
    with online(3) as ws:
        assert ws.reply()[1]["command_id"] == second
        quiet(ws, 4)


def test_a_connector_that_lost_its_memory_does_not_get_it_again(online, ask):
    """It may have carried it out already, and could not know."""
    with online() as ws:
        ws.send(registered(1), turn_started(2))
        ws.confirmed(1), ws.confirmed(2)
        ask("message.send", TEXT)
        assert ws.reply()[0] == "command.send"
    with online(0, stream_id=SECOND) as ws:
        ws.send(message("heartbeat", payload={"last_sequence": 0}, stream_id=SECOND), turn_started(1, stream_id=SECOND))
        ws.confirmed(1)


def test_an_expired_command_is_not_sent(online, ask, admin):
    with online() as ws:
        ws.send(registered(1), turn_started(2))
        ws.confirmed(1), ws.confirmed(2)
    ask("message.send", TEXT)
    admin.execute("alter table commands disable trigger command_rules")
    admin.execute("update commands set expires_at = now() - interval '1 second'")
    admin.execute("alter table commands enable trigger command_rules")
    with online(2) as ws:
        quiet(ws, 3)


def test_withdrawing_what_the_connector_already_has(online, ask):
    with online() as ws:
        ws.send(registered(1), turn_started(2))
        ws.confirmed(1), ws.confirmed(2)
        c = ask("message.send", TEXT)["command_id"]
        ws.reply()
        assert ask(None, request="command.withdraw", command_id=c)["status"] == "pending"
        assert ws.reply() == ("command.withdraw", {"command_id": c})
        ws.send(answer("acknowledged", 3, c), done(4, c, "failed", "withdrawn"))
        while ws.reply() != ("events.confirmed", {"sequence": 4}):
            pass
        v = ask(None, request="command.withdraw", command_id=c)
        assert (v["status"], v["reason"]) == ("failed", "withdrawn")
        quiet(ws, 5)


def test_only_the_connector_of_the_agent_gets_it(online, ask, new_token, two_tenants, admin):
    with online() as ws:
        ws.send(registered(1), turn_started(2))
        ws.confirmed(1), ws.confirmed(2)
        c = ask("message.send", TEXT)["command_id"]
        assert ws.reply()[0] == "command.send"
        for who in two_tenants:  # another computer of the same classroom, and a stranger
            with online(0, token=new_token(who)) as other:
                mine = "a9e10000-0000-4000-8000-000000000007"
                other.send(registered(1, agent_id=mine), answer("acknowledged", 2, c, agent_id=mine), message("heartbeat", payload={"last_sequence": 2}))
                other.confirmed(1), other.confirmed(2)
    assert admin.execute("select status from commands").fetchall() == [("pending",)]


@pytest.mark.parametrize("about,expected", [(True, "The user marks this step as wrong: git push."), (False, "The user marks something in this session as wrong.")])
def test_a_correction_without_words_gets_one_fixed_sentence(online, ask, about, expected):
    first, turn = registered(1), turn_started(2)
    call = message("tool.requested", 3, {"tool_name": "Bash", "tool_kind": "execute", "targets": [], "input_digest": "k1:1", "summary": "git push", "effects": [],
                                         "check_kind": None, "rule_hits": [], "message_to_agent_id": None, "time_limit_ms": None}, session_id="s1", tool_call_id="c1")
    failed = message("tool.failed", 4, {"exit_code": 1, "error_kind": "exit_code", "error_line": None, "result_digest": None, "duration_ms": None},
                     session_id="s1", tool_call_id="c1")
    with online() as ws:
        ws.send(first, turn, call, failed)
        for n in range(1, 5):
            ws.confirmed(n)
        ask("feedback.corrective", {"gesture": "bat", "text": None, "about": {"event_id": (failed if about else turn)["event_id"]}, "remember": False})
        assert ws.reply()[1]["payload"]["text"] == expected


def test_positive_feedback_is_never_sent(online, ask):
    with online() as ws:
        ws.send(registered(1), turn_started(2))
        ws.confirmed(1), ws.confirmed(2)
        ask("feedback.positive", {"gesture": "kiss", "text": "Good", "about": None, "remember": False})
        quiet(ws, 3)


def test_an_answer_with_nonsense_does_not_break_the_link(online):
    with online() as ws:
        ws.send(registered(1), answer("acknowledged", 2, "x" * 200), done(3, str(uuid.uuid4())))
        for n in (1, 2, 3):
            ws.confirmed(n)
