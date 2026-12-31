"""Cancel ends the turn at the next tool call. Disconnect stops sharing and leaves the agent alone."""

from conftest import ROOT, brief, hook, queued, use
from helpers import command, finished, held, make_office, office, outcome, send, until  # noqa: F401

from puppet_connector.store import Store


def start_turn(o):
    send(o, hook("SessionStart", source="startup"), hook("UserPromptSubmit"))


def cancel(o):
    return command(o, "cancel", {"confirmed": True})


def ended(answer):
    """The call is refused, and Claude Code is told to stop."""
    return answer["hookSpecificOutput"]["permissionDecision"] == "deny" and answer["continue"] is False


def test_the_next_call_is_refused_and_the_turn_ends(office):
    start_turn(office)
    c = cancel(office)
    assert finished(office) == {}
    [answer] = send(office, use("PreToolUse"))
    assert ended(answer)
    assert brief(office.store)[-5:] == ["tool.requested", "command.handed_over", "tool.refused", "turn.ended", "command.finished"]
    over, refused, turn, _ = queued(office.store)[-4:]
    assert (over["payload"], refused["payload"], refused["tool_call_id"]) == ({"route": "refusal"}, {"refused_by": "puppet_master"}, "c1")
    assert (turn["payload"]["outcome"], turn["turn_id"], turn["source"]["mechanism"]) == ("cancelled", "p1", "connector")
    assert finished(office) == {c: ("succeeded", None)}


def test_late_calls_of_the_cancelled_turn_do_not_start_it_again(office):
    start_turn(office)
    cancel(office)
    send(office, use("PreToolUse"))
    before = brief(office.store)
    assert all(ended(a) for a in send(office, use("PreToolUse", "c2"), use("PreToolUse", "c3", agent_id="h1")))
    assert brief(office.store) == before
    assert send(office, hook("UserPromptSubmit", prompt_id="p2"), use("PreToolUse", "c4", prompt_id="p2")) == [{}, {}]


def test_a_held_call_is_ended_at_once(office):
    start_turn(office)
    command(office, "pause")
    calls = [held(office, use("PreToolUse", f"c{n}")) for n in range(2)]
    until(lambda: brief(office.store).count("tool.requested") == 2)
    c = cancel(office)
    assert all(ended(call.result()) for call in calls)
    assert outcome(office, c) == ("succeeded", None)
    kinds = brief(office.store)
    assert (kinds.count("hold.ended"), kinds.count("turn.ended"), kinds.count("tool.refused")) == (1, 1, 2)


def test_a_helper_is_stopped_and_the_agent_itself_follows(office):
    start_turn(office)
    c = cancel(office)
    assert ended(send(office, use("PreToolUse", "h", agent_id="h1"))[0])
    assert finished(office) == {} and "turn.ended" not in brief(office.store)  # only the helper has stopped
    send(office, use("PreToolUse"))
    assert outcome(office, c) == ("succeeded", None)


def test_when_the_turn_ends_first(office):
    start_turn(office)
    c = cancel(office)
    message = command(office, "message.send", {"text": "And one more thing.", "remember": False})
    assert send(office, hook("Stop", background_tasks=[])) == [{}]  # a message must not keep a turn going that has to end
    assert finished(office) == {c: ("failed", "turn_ended")}
    assert outcome(office, cancel(office)) == ("failed", "nothing_running")
    assert "one more thing" in str(send(office, hook("UserPromptSubmit", prompt_id="p2")))
    send(office, use("PreToolUse", prompt_id="p2"))
    assert outcome(office, message) == ("succeeded", None)


def test_disconnect_stops_sharing_and_lets_everything_go(office):
    start_turn(office)
    command(office, "pause")
    call = held(office, use("PreToolUse"))
    until(lambda: "hold.engaged" in brief(office.store))
    message = command(office, "message.send", {"text": "Hello.", "remember": False})
    c = command(office, "disconnect", session=None)
    assert call.result() == {}
    assert (outcome(office, message), outcome(office, c)) == (("failed", "disconnected"), ("succeeded", None))
    kinds = brief(office.store)
    assert kinds.index("hold.ended") < kinds.index("agent.disconnected") < len(kinds) - 1 and kinds[-1] == "command.finished"
    before = len(queued(office.store))
    send(office, use("PostToolUse", tool_response={}), hook("Stop", background_tasks=[]), hook("SessionStart", "s2", source="startup"))
    assert len(queued(office.store)) == before
    assert outcome(office, command(office, "message.send", {"text": "Hello.", "remember": False}, session="s2")) == ("failed", "disconnected")


def test_a_disconnected_agent_comes_back_only_when_the_user_shares_it_again(make_office, tmp_path):
    office = make_office(share=False)
    office.store.share(ROOT, "Shop")
    office = make_office(share=False)
    start_turn(office)
    command(office, "disconnect", session=None)
    office = make_office(share=False)
    before = len(queued(office.store))
    send(office, use("PreToolUse"))
    assert len(queued(office.store)) == before
    other = Store(tmp_path / "queue.db")  # the share command runs beside the connector
    other.share(ROOT, "Shop")
    other.close()
    send(office, use("PreToolUse", "c2"))
    assert brief(office.store)[-1] == "tool.requested" and len(office.store.agents()) == 1
