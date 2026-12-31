"""The state rules of document 05, sections 4 and 7. The scenarios are the contract's own."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from puppet_backend.state import AgentState

SCENARIOS = json.loads((Path(__file__).parents[3] / "contracts/examples/state-scenarios.json").read_text(encoding="utf-8"))
START = datetime(2027, 1, 5, 9, tzinfo=timezone.utc)


def at(seconds):
    return START + timedelta(seconds=seconds)


def agent(*steps, checks=True):
    a = AgentState(checks, at(0))
    for n, (seconds, kind, *rest) in enumerate(steps):
        a.apply({"event_id": n, "type": kind, "payload": {}, "evidence": "observed"} | (rest[0] if rest else {}), at(seconds))
    return a


def ended(outcome="completed", helpers=0):
    return {"payload": {"outcome": outcome, "error_kind": None, "background": {"subagents": helpers}}}


def check(activity, process="alive"):
    return {"payload": {"process": process, "activity": activity, "waiting_for": None}}


def test_there_are_18_scenarios():
    assert len(SCENARIOS) == 18


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s["name"])
def test_scenario(scenario):
    a = AgentState(scenario["checks"], at(0))
    for n, step in enumerate(scenario["steps"]):
        now = at(step["at"])
        if "link" in step:
            a.set_link(step["link"], now)
        elif "type" in step:
            a.apply({"event_id": n, "evidence": "observed", **step}, now)
        v = a.view(now)
        found = [v["state"], v["reason"], v["also"], v["last_known_state"], v["possibly_incomplete"]]
        assert found == [*step["expect"], step.get("also", []), step.get("last_known"), step.get("possibly_incomplete", False)], (n, step)


def test_a_change_names_its_event_and_the_state_before_it():
    a = agent((0, "turn.started"), (5, "approval.requested", {"payload": {"request_id": "q", "kind": "question", "summary": "A question"}}))
    v = a.view(at(9))
    assert (v["previous_state"], v["since"], v["caused_by"], v["evidence"]) == ("working", at(5), 1, "observed")
    assert v["waiting_for"] == {"kind": "question", "summary": "A question"}


def test_a_clock_change_has_no_event_and_began_when_the_limit_passed():
    v = agent((0, "turn.started")).view(at(500))
    assert (v["state"], v["since"], v["caused_by"], v["evidence"]) == ("unknown", at(120), None, "inferred")


def test_a_missed_end_is_marked_inferred():
    assert agent((0, "turn.started"), (60, "agent.checked", check("idle"))).view(at(60))["evidence"] == "inferred"


def test_a_check_that_failed_does_not_keep_the_agent_alive():
    assert agent((0, "turn.started"), (100, "agent.checked", check("unknown", "unknown"))).view(at(130))["reason"] == "agent_silent"


def test_a_check_can_show_waiting_and_clear_it():
    a = agent((0, "turn.started"), (60, "agent.checked", check("waiting")))
    assert (a.view(at(60))["state"], a.view(at(60))["reason"]) == ("waiting", "other")
    a.apply({"event_id": 9, "type": "agent.checked", "evidence": "observed", **check("busy")}, at(120))
    assert a.view(at(120))["state"] == "working"


def test_a_check_during_a_hold_does_not_clear_an_open_request():
    a = agent((0, "turn.started"), (1, "approval.requested", {"payload": {"request_id": "q", "kind": "permission", "summary": ""}}),
              (2, "hold.engaged", {"payload": {"ends_at": "2027-01-05T09:09:00.000Z"}}), (60, "agent.checked", check("busy")))
    v = a.view(at(60))
    assert (v["also"], v["pause"], v["hold_ends_at"]) == (["waiting", "working"], "holding", "2027-01-05T09:09:00.000Z")


def test_a_new_call_after_the_end_reopens_the_turn_but_a_helpers_or_a_finished_call_does_not():
    base = [(0, "turn.started"), (1, "tool.succeeded", {"tool_call_id": "c1"}), (2, "turn.ended", ended())]
    assert agent(*base, (3, "tool.requested", {"tool_call_id": "c2"})).view(at(3))["state"] == "working"
    assert agent(*base, (3, "tool.requested", {"tool_call_id": "c1"})).view(at(3))["state"] == "idle"
    assert agent(*base, (3, "tool.requested", {"tool_call_id": "c3", "subagent_id": "h"})).view(at(3))["state"] == "idle"


def test_a_result_that_comes_before_its_request_leaves_no_open_call():
    a = agent((0, "turn.started"), (1, "tool.succeeded", {"tool_call_id": "c1"}), (1, "tool.requested", {"tool_call_id": "c1"}), checks=False)
    assert a.view(at(130))["reason"] == "agent_silent"  # an open call would have ten minutes


def test_a_helpers_request_outlives_the_turn():
    a = agent((0, "turn.started"), (1, "subagent.started", {"subagent_id": "h"}),
              (2, "approval.requested", {"subagent_id": "h", "payload": {"request_id": "q", "kind": "permission", "summary": ""}}),
              (3, "turn.ended", ended(helpers=1)))
    assert (a.view(at(3))["state"], a.view(at(3))["also"], a.view(at(3))["helpers_running"]) == ("waiting", ["working"], 1)
    a.apply({"event_id": 9, "type": "subagent.ended", "subagent_id": "h", "payload": {}, "evidence": "observed"}, at(4))
    assert a.view(at(4))["state"] == "idle"


def test_after_the_end_only_a_new_session_counts():
    s1, s2 = {"session_id": "s1"}, {"session_id": "s2"}
    a = agent((0, "session.started", s1), (1, "session.ended", s1), (2, "tool.succeeded", {**s1, "tool_call_id": "c"}), (2, "turn.started", s1))
    assert a.view(at(2))["state"] == "ended"
    a.apply({"event_id": 7, "type": "turn.started", "payload": {}, "evidence": "observed", **s2}, at(3))  # its start was lost
    assert (a.view(at(3))["state"], a.view(at(3))["session_id"]) == ("working", "s2")
    a.apply({"event_id": 8, "type": "session.ended", "payload": {}, "evidence": "observed", **s1}, at(4))  # late, from the old one
    assert a.view(at(4))["state"] == "working"


def test_nothing_runs_in_a_closed_session():
    v = agent((0, "turn.started"), (1, "subagent.started", {"subagent_id": "h"}), (2, "session.ended")).view(at(2))
    assert (v["state"], v["also"], v["helpers_running"]) == ("ended", [], 0)


def test_a_late_goodbye_turns_a_crash_into_an_end():
    a = agent((0, "turn.started"), (60, "agent.checked", check("unknown", "gone")), (61, "session.ended"))
    assert (a.view(at(61))["state"], a.view(at(61))["reason"]) == ("ended", "closed_mid_work")


def test_sharing_that_stopped_for_one_agent_is_unknown_until_it_is_seen_again():
    a = agent((0, "turn.started"), (1, "agent.disconnected", {"payload": {"reason": "by_user"}}))
    v = a.view(at(900))
    assert (v["reason"], v["last_known_state"], v["since"]) == ("disconnected", "working", at(1))
    a.apply({"event_id": 9, "type": "turn.started", "payload": {}, "evidence": "observed"}, at(901))
    assert a.view(at(901))["state"] == "working"
