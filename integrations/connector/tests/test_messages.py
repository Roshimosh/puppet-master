"""Messages and corrections: added to the agent's context at its next hook, and confirmed by the one after that."""

from conftest import brief, hook, queued, use
from helpers import command, finished, make_office, office, outcome, send  # noqa: F401


def start_turn(o):
    send(o, hook("SessionStart", source="startup"), hook("UserPromptSubmit"))


def say(o, text="Use the helper.", kind="message.send", **more):
    return command(o, kind, {"text": text, "remember": False}, **more)


def context(answer):
    return answer["hookSpecificOutput"]["additionalContext"]


def routes(o):
    return [e["payload"]["route"] for e in queued(o.store) if e["type"] == "command.handed_over"]


def test_a_running_agent_gets_it_after_its_next_tool_call(office):
    start_turn(office)
    first, second = say(office), say(office, "Only the cart tests.", "feedback.corrective")
    assert send(office, use("PreToolUse")) == [{}] and finished(office) == {}
    [answer] = send(office, use("PostToolUse", tool_response={}))
    assert answer["hookSpecificOutput"]["hookEventName"] == "PostToolUse"
    assert context(answer) == ("Message from the user, sent through Puppet Master: Use the helper.\n\n"
                               "Correction from the user, sent through Puppet Master: Only the cart tests.")
    assert routes(office) == ["after_tool"] * 2 and finished(office) == {}  # handed over is not delivered
    assert send(office, hook("PostToolBatch")) == [{}]
    assert finished(office) == {first: ("succeeded", None), second: ("succeeded", None)}


def test_a_turn_that_would_end_goes_on_with_it(office):
    start_turn(office)
    c = say(office)
    [answer] = send(office, hook("Stop", background_tasks=[]))
    assert answer["hookSpecificOutput"]["hookEventName"] == "Stop" and "Use the helper." in context(answer)
    assert "turn.ended" not in brief(office.store) and routes(office) == ["turn_end"]
    assert send(office, hook("Stop", background_tasks=[], stop_hook_active=True)) == [{}]
    assert finished(office) == {c: ("succeeded", None)} and brief(office.store).count("turn.ended") == 1


def test_an_idle_agent_gets_it_with_the_next_prompt(office):
    start_turn(office)
    send(office, hook("Stop", background_tasks=[]))
    c = say(office)
    [answer] = send(office, hook("UserPromptSubmit", prompt_id="p2"))
    assert "Use the helper." in context(answer) and routes(office) == ["next_prompt"]
    send(office, use("PreToolUse", prompt_id="p2"))
    assert outcome(office, c) == ("succeeded", None)


def test_a_helper_does_not_get_it_and_does_not_confirm_it(office):
    start_turn(office)
    c = say(office)
    assert send(office, use("PostToolUse", "h", agent_id="h1", tool_response={})) == [{}]
    send(office, use("PostToolUse", tool_response={}), use("PreToolUse", "h2", agent_id="h1"))
    assert finished(office) == {}
    send(office, hook("PostToolBatch"))
    assert outcome(office, c) == ("succeeded", None)


def test_an_interrupt_is_no_confirmation(office):
    start_turn(office)
    c = say(office)
    send(office, use("PostToolUse", tool_response={}), hook("Interrupt", source="user"))
    assert finished(office) == {}
    send(office, hook("SessionEnd", reason="other"))
    assert outcome(office, c) == ("timed_out", "no_confirmation")


def test_what_was_not_handed_over_fails_with_the_session(office):
    start_turn(office)
    c = say(office)
    send(office, hook("SessionEnd", reason="other"))
    assert outcome(office, c) == ("failed", "session_ended")
    send(office, hook("SessionStart", "s2", source="startup"))
    assert outcome(office, say(office)) == ("failed", "session_changed")


def test_long_messages_stay_below_the_limit_of_claude_code(office):
    start_turn(office)
    for n in range(6):
        say(office, str(n) * 2000)
    [first] = send(office, use("PostToolUse", tool_response={}))
    [second] = send(office, use("PostToolUse", "c2", tool_response={}))
    assert len(context(first)) < 10_000 and "0" * 2000 in context(first) and "5" * 2000 in context(second)
    assert len(routes(office)) == 6


def test_an_expired_message_is_never_handed_over(office):
    start_turn(office)
    c = say(office, seconds=0)
    assert send(office, use("PostToolUse", tool_response={})) == [{}] and outcome(office, c) == ("timed_out", "expired")


def test_after_a_restart_nothing_is_said_twice(make_office):
    office = make_office()
    start_turn(office)
    first = say(office)
    send(office, use("PostToolUse", tool_response={}))
    second = say(office, "Second.")
    office.stop()
    office = make_office()
    assert finished(office) == {first: ("timed_out", "no_confirmation")}
    [answer] = send(office, use("PostToolUse", "c2", tool_response={}))
    assert context(answer) == "Message from the user, sent through Puppet Master: Second."
    send(office, hook("PostToolBatch"))
    assert outcome(office, second) == ("succeeded", None)


def test_the_text_is_not_kept_once_it_is_over(office):
    start_turn(office)
    say(office, "hunter2 words")
    send(office, use("PostToolUse", tool_response={}), hook("PostToolBatch"))
    assert office.store._one("select count(*) from commands where payload is not null") == 0
    assert "hunter2 words" not in str(queued(office.store))


def test_the_agent_is_not_kept_going_for_ever(office):
    """Claude Code stops listening after eight times in a row. What is left waits for the user's next prompt."""
    start_turn(office)
    kept = []
    for n in range(8):
        say(office, f"Message {n}.")
        kept.append(bool(send(office, hook("Stop", background_tasks=[]))[0]))
    assert kept == [True] * 7 + [False]
    assert "Message 7." in context(send(office, hook("UserPromptSubmit", prompt_id="p2"))[0])
    say(office)
    assert send(office, hook("Stop", background_tasks=[], prompt_id="p2")) != [{}]  # it counts from the start again


def test_an_answer_that_was_never_read_is_not_confirmed(office, monkeypatch):
    start_turn(office)
    c = say(office)
    monkeypatch.setattr(office.desk, "written", lambda *_: None)  # as when Claude Code has gone before the end of the answer
    send(office, use("PostToolUse", tool_response={}), hook("PostToolBatch"))
    assert finished(office) == {}
    send(office, hook("SessionEnd", reason="other"))
    assert outcome(office, c) == ("timed_out", "no_confirmation")
