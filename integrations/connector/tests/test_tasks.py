"""Homework: a task starts when a turn ends, and gets a turn of its own."""

from conftest import brief, hook, queued, use
from helpers import command, finished, make_office, office, outcome, send  # noqa: F401


def start_turn(o, prompt="p1"):
    send(o, hook("SessionStart", source="startup"), hook("UserPromptSubmit", prompt_id=prompt))


def assign(o, title="Fix the cart", session=None, **more):
    return command(o, "task.assign", {"title": title, "text": "Run the cart tests.", "check_kind": "test", "depends_on": []}, session=session, **more)


def stop(o, **more):
    return send(o, hook("Stop", background_tasks=[], **more))[0]


def context(answer):
    return answer["hookSpecificOutput"]["additionalContext"]


def test_a_task_starts_when_the_turn_ends(office):
    start_turn(office)
    t = assign(office)
    assert send(office, use("PreToolUse"), use("PostToolUse", tool_response={})) == [{}, {}]  # it does not disturb the present work
    assert context(stop(office)) == "Task from the user, sent through Puppet Master: Fix the cart\n\nRun the cart tests."
    assert brief(office.store)[-3:] == ["turn.ended", "command.handed_over", "turn.started"]
    ended, over, started = queued(office.store)[-3:]
    assert (ended["payload"]["outcome"], over["payload"]) == ("completed", {"route": "turn_end"})
    assert (started["task_id"], started["evidence"], started["payload"], started["session_id"]) == (t, "inferred", {"trigger": "unknown"}, "s1")
    assert finished(office) == {}
    send(office, use("PreToolUse", "c2"))
    assert outcome(office, t) == ("succeeded", None)
    assert stop(office) == {} and brief(office.store)[-1] == "turn.ended"


def test_a_message_comes_before_a_task(office):
    start_turn(office)
    first, second = assign(office), assign(office, "Then this")
    message = command(office, "message.send", {"text": "Hello.", "remember": False})
    assert "Hello." in context(stop(office)) and "turn.ended" not in brief(office.store)
    assert "Fix the cart" in context(stop(office)) and outcome(office, message) == ("succeeded", None)
    assert "Then this" in context(stop(office))  # one at a time
    assert finished(office)[first] == ("succeeded", None) and second not in finished(office)


def test_a_task_waits_for_the_users_next_turn_or_session(office):
    start_turn(office)
    stop(office)
    t = assign(office, session="s1")
    assert send(office, hook("SessionEnd", reason="other"), hook("SessionStart", "s2", source="startup"), hook("UserPromptSubmit", "s2")) == [{}] * 3
    assert finished(office) == {}
    assert "Fix the cart" in context(send(office, hook("Stop", "s2", background_tasks=[]))[0])
    send(office, use("PreToolUse", session="s2"))
    assert outcome(office, t) == ("succeeded", None)


def test_a_task_for_a_session_that_was_replaced(office):
    start_turn(office)
    send(office, hook("SessionEnd", reason="other"), hook("SessionStart", "s2", source="startup"))
    assert outcome(office, assign(office, session="s1")) == ("failed", "session_changed")


def test_a_task_does_not_start_after_a_turn_that_broke_off_or_was_cancelled(office):
    start_turn(office)
    t = assign(office)
    assert send(office, hook("Interrupt", source="user")) == [{}]
    send(office, hook("UserPromptSubmit", prompt_id="p2"))
    command(office, "cancel", {"confirmed": True})
    assert stop(office, prompt_id="p2") == {} and t not in finished(office)


def test_a_session_that_ends_after_the_handing_over(office):
    start_turn(office)
    t = assign(office)
    stop(office)
    send(office, hook("SessionEnd", reason="other"))
    assert outcome(office, t) == ("timed_out", "no_confirmation")


def test_the_agent_is_not_kept_going_for_ever(office):
    """Claude Code stops listening after eight times in a row. What is left waits for the user's next turn."""
    start_turn(office)
    for n in range(9):
        assign(office, f"Task {n}")
    assert [bool(stop(office)) for _ in range(9)] == [True] * 7 + [False] * 2
    send(office, hook("UserPromptSubmit", prompt_id="p2"))
    assert "Task 7" in context(stop(office, prompt_id="p2"))
