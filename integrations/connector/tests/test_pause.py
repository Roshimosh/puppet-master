"""Pause and resume with a real hold (docs/assessment/06). The hooks go through the real address, as Claude Code sends them."""

import http.client
import json
import threading
import time
from datetime import datetime

import pytest
from conftest import KEY, brief, hook, queued, use
from helpers import DENIED, command, finished, held, make_office, office, outcome, send, until  # noqa: F401
from test_hooks import post

from puppet_connector.connector import Connector
from puppet_connector.store import Store


def start_turn(o):
    send(o, hook("SessionStart", source="startup"), hook("UserPromptSubmit"))


def test_a_pause_holds_the_next_call_until_resume(office):
    start_turn(office)
    pause = command(office, "pause")
    assert finished(office) == {} and brief(office.store)[-1] == "command.acknowledged"  # requested, and nothing is held yet
    call = held(office, use("PreToolUse"))
    until(lambda: finished(office) == {pause: ("succeeded", None)})
    assert call.answer is None  # it waits
    assert brief(office.store)[-3:] == ["tool.requested", "hold.engaged", "command.finished"]
    engaged = queued(office.store)[-2]
    ends_in = datetime.fromisoformat(engaged["payload"]["ends_at"]) - datetime.fromisoformat(engaged["occurred_at"])
    assert (engaged["tool_call_id"], engaged["session_id"], round(ends_in.total_seconds())) == ("c1", "s1", 540)
    resume = command(office, "resume")
    assert call.result() == {}  # no opinion, so Claude Code's own rules still apply
    assert finished(office) == {pause: ("succeeded", None), resume: ("succeeded", None)}
    assert brief(office.store)[-3:] == ["command.acknowledged", "hold.ended", "command.finished"]
    assert send(office, use("PreToolUse", "c2")) == [{}]  # the next one is free


def test_calls_of_helpers_and_parallel_calls_are_held_too(office):
    start_turn(office)
    command(office, "pause")
    calls = [held(office, use("PreToolUse", f"c{n}", **more)) for n, more in enumerate(({}, {}, {"agent_id": "h1"}))]
    until(lambda: brief(office.store).count("tool.requested") == 3)
    assert [c.answer for c in calls] == [None] * 3 and brief(office.store).count("hold.engaged") == 1
    assert send(office, use("PreToolUse", "x", session="s2")) == [{}]  # another session is not
    command(office, "resume")
    assert [c.result() for c in calls] == [{}] * 3 and brief(office.store).count("hold.ended") == 1


def test_at_the_limit_only_the_waiting_call_is_refused(office):
    start_turn(office)
    command(office, "pause")
    call = held(office, use("PreToolUse"))
    until(lambda: "hold.engaged" in brief(office.store))
    office.clock.now += 539
    time.sleep(1.2)  # it looks at the clock every second
    assert call.answer is None
    office.clock.now += 1
    answer = call.result()["hookSpecificOutput"]
    assert set(call.answer) == {"hookSpecificOutput"}  # the turn goes on
    assert (answer["hookEventName"], answer["permissionDecision"]) == DENIED and "Do not retry" in answer["permissionDecisionReason"]
    until(lambda: brief(office.store)[-2:] == ["hold.ended", "tool.refused"])
    ended, refused = queued(office.store)[-2:]
    assert (ended["payload"], refused["payload"], refused["tool_call_id"]) == ({"reason": "lapsed"}, {"refused_by": "puppet_master"}, "c1")
    assert send(office, use("PreToolUse", "c2")) == [{}]
    assert outcome(office, command(office, "resume")) == ("failed", "not_held")


def test_the_turn_ends_before_the_next_call(office):
    start_turn(office)
    pause = command(office, "pause")
    send(office, hook("Stop", background_tasks=[]))
    assert finished(office) == {pause: ("failed", "turn_ended")}
    send(office, hook("UserPromptSubmit", prompt_id="p2"))
    assert send(office, use("PreToolUse", prompt_id="p2")) == [{}]  # a later turn is not caught by surprise


@pytest.mark.parametrize("name", ["Interrupt", "SessionEnd", "StopFailure"])
def test_a_hold_ends_with_its_turn(office, name):
    start_turn(office)
    command(office, "pause")
    call = held(office, use("PreToolUse"))
    until(lambda: "hold.engaged" in brief(office.store))
    send(office, hook(name))
    assert call.result() == {}
    assert next(e for e in queued(office.store) if e["type"] == "hold.ended")["payload"] == {"reason": "turn_ended"}


def test_a_held_call_whose_program_was_killed(office):
    start_turn(office)
    command(office, "pause")
    c = http.client.HTTPConnection("127.0.0.1", office.server.port, timeout=5)
    c.request("POST", "/hold", json.dumps(use("PreToolUse")), {"Authorization": "Bearer " + "h" * 43})
    until(lambda: "hold.engaged" in brief(office.store))
    c.close()
    until(lambda: brief(office.store)[-1] == "hold.ended", 5)


def test_what_cannot_be_paused_or_resumed(office):
    start_turn(office)
    first, second = command(office, "pause"), command(office, "pause")
    assert finished(office) == {second: ("failed", "already_held")}
    resume = command(office, "resume")  # nothing was held yet
    assert finished(office) == {second: ("failed", "already_held"), first: ("failed", "withdrawn"), resume: ("succeeded", None)}
    assert send(office, use("PreToolUse")) == [{}]
    send(office, hook("Stop", background_tasks=[]))
    assert outcome(office, command(office, "pause")) == ("failed", "nothing_to_hold")
    send(office, hook("SessionEnd", reason="other"))
    assert outcome(office, command(office, "pause")) == ("failed", "session_ended")


def test_an_old_hook_that_cannot_wait_is_not_held(office):
    """Its limit is 2 seconds, after which the call would run and the pause would be lost without a sign."""
    start_turn(office)
    pause = command(office, "pause")
    assert post(office.server, json.dumps(use("PreToolUse")).encode(), token="h" * 43, path="/hook") == (200, b"{}")
    until(lambda: finished(office) == {pause: ("failed", "not_supported")})


def test_an_expired_or_repeated_or_withdrawn_command_does_nothing(office):
    start_turn(office)
    late = command(office, "pause", seconds=-1)
    assert finished(office) == {late: ("timed_out", "expired")}
    pause = command(office, "pause")
    command(office, None, command_id=pause)
    command(office, None, command_id="c0de0000-0000-4000-8000-00000000dead")
    assert finished(office)[pause] == ("failed", "withdrawn")
    before = len(queued(office.store))
    command(office, "pause", command_id=pause)
    assert send(office, use("PreToolUse")) == [{}] and len(queued(office.store)) == before + 1


def test_a_command_that_expires_while_it_waits(office):
    start_turn(office)
    pause = command(office, "pause", seconds=10)
    office.clock.now += 10
    assert send(office, use("PreToolUse")) == [{}]
    assert finished(office) == {pause: ("timed_out", "expired")}


def test_a_connector_that_stops_lets_the_call_go(office):
    start_turn(office)
    command(office, "pause")
    call = held(office, use("PreToolUse"))
    until(lambda: "hold.engaged" in brief(office.store))
    office.stop()
    assert call.result() == {}
    assert queued(office.store)[-1]["payload"] == {"reason": "connector_restarted"}


def test_a_restart_keeps_what_was_waiting_and_does_nothing_twice(make_office, tmp_path):
    office = make_office()
    start_turn(office)
    pause = command(office, "pause")
    office.stop()
    office = make_office()
    assert finished(office) == {}
    call = held(office, use("PreToolUse"))
    until(lambda: finished(office) == {pause: ("succeeded", None)})
    # The connector is killed during the hold: nothing is said, and the next one reports it.
    office.store.close()
    store = Store(tmp_path / "queue.db")
    third = Connector(store, KEY, "h" * 43, "ws://127.0.0.1:9", "t", 0, list_sessions=lambda: [])
    third.server.start()
    until(lambda: brief(store)[-1] == "hold.ended")
    assert queued(store)[-1]["payload"] == {"reason": "connector_restarted"}
    third.stop()
    store.close()
    del call


def test_a_fault_in_the_commands_never_reaches_the_agent(office, monkeypatch, caplog):
    start_turn(office)
    command(office, "pause")

    def fail(*_):
        raise ValueError("hunter2")
    monkeypatch.setattr(office.desk, "_call", fail)
    assert send(office, use("PreToolUse")) == [{}]
    assert brief(office.store)[-1] == "tool.requested" and "hunter2" not in caplog.text


def test_a_stuck_connector_does_not_hold_the_agent(office):
    start_turn(office)
    command(office, "pause")
    release = threading.Event()

    def hog():
        with office.desk._lock:
            release.wait(10)
    t = threading.Thread(target=hog)
    t.start()
    started = time.monotonic()
    call = held(office, use("PreToolUse"))
    assert call.result(5) == {} and time.monotonic() - started < 3
    release.set()
    t.join()
