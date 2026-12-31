"""What each hook of Claude Code becomes (the table in section 6 of document 05)."""

import json
import os

import pytest
from conftest import ROOT, brief, hook, queued, use

from puppet_connector.claude_code import ClaudeCode


def feed(claude, clock, *hooks):
    for h in hooks:
        clock.now += 1
        claude.handle(h, clock.now)


def last(store, kind):
    return [e for e in queued(store) if e["type"] == kind][-1]


def test_an_ordinary_turn(claude, clock, store):
    feed(claude, clock, hook("SessionStart", source="startup", model="claude-haiku-5-5"), hook("UserPromptSubmit", prompt="hunter2"),
         use("PreToolUse"), use("PostToolUse", tool_response={"stdout": "hunter2"}, duration_ms=12),
         hook("PostToolBatch", tool_calls=[]), hook("Stop", last_assistant_message="hunter2", background_tasks=[]), hook("SessionEnd", reason="prompt_input_exit"))
    assert brief(store, ()) == ["agent.registered", "session.started", "turn.started", "tool.requested", "tool.succeeded", "turn.ended", "session.ended"]
    text = json.dumps(queued(store))
    assert "hunter2" not in text and ROOT not in text and json.dumps(ROOT)[1:-1] not in text
    e = last(store, "tool.requested")
    assert (e["session_id"], e["turn_id"], e["tool_call_id"], e["platform"], e["synthetic"], e["source"]) == (
        "s1", "p1", "c1", "claude_code", False, {"mechanism": "hook", "name": "PreToolUse"})
    assert last(store, "session.started")["payload"] == {"start_kind": "new", "title": None, "model": "claude-haiku-5-5", "previous_session_id": None}
    assert last(store, "tool.succeeded")["payload"]["duration_ms"] == 12
    assert last(store, "session.ended")["payload"] == {"reason": "user_exit"}


def test_a_folder_that_is_not_shared_sends_nothing(claude, clock, store):
    feed(claude, clock, hook("SessionStart", source="startup", cwd=os.path.dirname(ROOT)), hook("Stop", session="s2", cwd=ROOT + "-other"))
    assert queued(store) == []


def test_a_session_keeps_its_agent_when_it_changes_folder(claude, clock, store):
    feed(claude, clock, hook("SessionStart", source="startup"), hook("Stop", cwd=os.path.dirname(ROOT)))
    assert brief(store) == ["session.started", "turn.ended"]


def test_broken_and_hostile_payloads_do_no_harm(claude, clock, store):
    feed(claude, clock, {}, [], None, {"hook_event_name": "Stop"}, hook("Stop", session="x y\n"), hook("Stop", session=5), hook("Nonsense"), hook("MessageDisplay", delta="hunter2"),
         hook("PreToolUse"), use("PreToolUse", tool_input="hunter2"), use("PostToolUseFailure", error=None), hook("Stop", background_tasks="hunter2"),
         hook("StopFailure", error={"a": 1}), hook("SubagentStart", agent_id="h1", agent_type="hunter2"), hook("SessionStart", source=None, model="hunter2 x"))
    assert "hunter2" not in json.dumps(queued(store))


def test_refusals_and_calls_that_vanish_are_closed_by_the_batch(claude, clock, store):
    asked = {"tool_input": {"command": "rm a"}}
    feed(claude, clock, hook("UserPromptSubmit"), use("PreToolUse", "c1", **asked), use("PreToolUse", "c2"),
         {**use("PermissionRequest", **asked), "tool_use_id": None}, hook("PostToolBatch", tool_calls=[]))
    request, refused, closed = [last(store, k) for k in ("approval.requested", "tool.refused", "tool.closed")]
    assert (request["tool_call_id"], request["payload"]["kind"], request["payload"]["summary"]) == ("c1", "permission", "rm")
    assert (refused["tool_call_id"], refused["payload"], refused["evidence"]) == ("c1", {"refused_by": "unknown"}, "inferred")
    assert (closed["tool_call_id"], closed["payload"], closed["evidence"]) == ("c2", {"outcome": "unknown"}, "inferred")


def test_a_request_that_fits_two_calls_names_neither_and_still_ends(claude, clock, store):
    feed(claude, clock, use("PreToolUse", "c1"), use("PreToolUse", "c2"), {**use("PermissionRequest"), "tool_use_id": None},
         use("PostToolUse", "c1"), use("PostToolUse", "c2"), hook("PostToolBatch", tool_calls=[]))
    assert "tool_call_id" not in last(store, "approval.requested")
    assert last(store, "approval.resolved")["payload"] == {"request_id": last(store, "approval.requested")["payload"]["request_id"], "resolution": "unknown"}


@pytest.mark.parametrize("tool,kind", [("AskUserQuestion", "question"), ("ExitPlanMode", "plan_approval")])
def test_a_question_waits_for_the_user_once(claude, clock, store, tool, kind):
    given = {"tool": tool, "tool_input": {"plan": "hunter2"}}
    feed(claude, clock, use("PreToolUse", **given), {**use("PermissionRequest", **given), "tool_use_id": None}, use("PostToolUse", **given))
    assert brief(store) == ["tool.requested", "approval.requested", "tool.succeeded"]
    assert last(store, "approval.requested")["payload"]["kind"] == kind


@pytest.mark.parametrize("error,interrupt,kind,payload", [
    ("Exit code 3\nhunter2", False, "tool.failed", {"exit_code": 3, "error_kind": "exit_code"}),
    ("Command timed out after 2m 0s hunter2", False, "tool.failed", {"exit_code": None, "error_kind": "time_limit"}),
    ("File does not exist. hunter2", False, "tool.failed", {"exit_code": None, "error_kind": "not_found"}),
    ("EACCES: permission denied hunter2", False, "tool.failed", {"exit_code": None, "error_kind": "access"}),
    ("hunter2", False, "tool.failed", {"exit_code": None, "error_kind": "other"}),
    ("hunter2", True, "tool.closed", {"outcome": "cancelled"})])
def test_failures(claude, clock, store, error, interrupt, kind, payload):
    feed(claude, clock, use("PreToolUse"), use("PostToolUseFailure", error=error, is_interrupt=interrupt))
    e = last(store, kind)
    assert {k: e["payload"][k] for k in payload} == payload and e["payload"].get("error_line") is None
    assert "hunter2" not in json.dumps(queued(store))


def test_work_sent_to_the_background_is_not_a_success(claude, clock, store):
    feed(claude, clock, use("PreToolUse"), use("PostToolUse", tool_response={"backgroundTaskId": "b1"}))
    assert last(store, "tool.closed")["payload"] == {"outcome": "detached"}


def test_changed_files(claude, clock, store):
    given = {"tool": "Write", "tool_input": {"file_path": os.path.join(ROOT, "a.txt"), "content": "hunter2"}}
    feed(claude, clock, use("PreToolUse", **given), use("PostToolUse", **given))
    assert last(store, "tool.succeeded")["payload"]["changed_files"] == [{"path": "a.txt", "outside": False}]


def test_helpers(claude, clock, store):
    feed(claude, clock, hook("SubagentStart", agent_id="h1", agent_type="Explore"), use("PreToolUse", "c9", agent_id="h1", agent_type="Explore"),
         hook("SubagentStop", agent_id="unknown", agent_type=""),
         hook("Stop", background_tasks=[{"type": "subagent"}, {"type": "shell", "command": "hunter2"}, {"type": "monitor"}]),
         hook("SubagentStop", agent_id="h1", agent_type="Explore"))
    assert brief(store) == ["subagent.started", "tool.requested", "turn.ended", "subagent.ended"]
    assert last(store, "tool.requested")["subagent_id"] == "h1"
    assert last(store, "turn.ended")["payload"]["background"] == {"subagents": 1, "commands": 1, "other": 1}


def test_only_background_helpers_outlive_an_interrupt(claude, clock, store):
    feed(claude, clock, hook("SubagentStart", agent_id="h1", agent_type="Explore"), hook("SubagentStart", agent_id="h2", agent_type="Explore"),
         use("PreToolUse", tool="Agent"), use("PostToolUse", tool="Agent", tool_response={"status": "async_launched", "agentId": "h2"}),
         hook("Interrupt", source="user", reason="stop"))
    p = last(store, "turn.ended")["payload"]
    assert (p["outcome"], p["interrupted_by"], p["background"]["subagents"]) == ("interrupted", "user", 1)


@pytest.mark.parametrize("error,kind", [("rate_limit", "rate_limit"), ("authentication_failed", "authentication"), ("billing_error", "billing"),
                                        ("max_output_tokens", "output_limit"), ("model_not_found", "request"), ("new_kind", "unknown")])
def test_a_turn_that_failed(claude, clock, store, error, kind):
    feed(claude, clock, hook("StopFailure", error=error, error_details="hunter2"))
    p = last(store, "turn.ended")["payload"]
    assert (p["outcome"], p["error_kind"]) == ("failed", kind)


def test_a_form_from_an_mcp_server(claude, clock, store):
    feed(claude, clock, hook("Elicitation", mcp_server_name="hunter2", message="hunter2"), hook("ElicitationResult", mcp_server_name="hunter2", action="decline"))
    asked, answered = last(store, "approval.requested")["payload"], last(store, "approval.resolved")["payload"]
    assert asked["kind"] == "form" and answered == {"request_id": asked["request_id"], "resolution": "denied"}


def test_compaction_is_not_a_new_session(claude, clock, store):
    feed(claude, clock, hook("SessionStart", source="startup"), hook("UserPromptSubmit"), hook("SessionStart", source="compact"))
    e = queued(store)[-1]
    assert (e["type"], e["payload"], e["evidence"]) == ("context.compacted", {"trigger": "automatic"}, "inferred")


def test_the_same_hook_from_two_settings_files_counts_once(claude, clock, store):
    twice = [h for h in (hook("SessionStart", source="startup"), hook("UserPromptSubmit"), use("PreToolUse"), use("PostToolUse")) for _ in range(2)]
    feed(claude, clock, *twice)
    assert brief(store) == ["session.started", "turn.started", "tool.requested", "tool.succeeded"]


def agents(store):
    return {e.get("session_id"): e["agent_id"] for e in queued(store) if e["type"] == "session.started"}


def test_which_agent_a_session_belongs_to(claude, clock, store):
    feed(claude, clock, hook("SessionStart", "s1", source="startup"), hook("SessionStart", "s2", source="startup"))
    a = agents(store)
    assert a["s1"] != a["s2"]  # two at once are two students
    assert [e["payload"]["name"] for e in queued(store) if e["type"] == "agent.registered"] == ["Shop", "Shop 2"]
    feed(claude, clock, hook("SessionEnd", "s1", reason="clear"), hook("SessionStart", "s3", source="clear"))
    assert agents(store)["s3"] == a["s1"] and last(store, "session.started")["payload"]["previous_session_id"] == "s1"
    feed(claude, clock, hook("SessionStart", "s4", source="fork"), hook("SessionEnd", "s2", reason="other"), hook("SessionStart", "s2", source="resume"))
    assert agents(store)["s4"] not in a.values() and agents(store)["s2"] == a["s2"]
    feed(claude, clock, hook("SessionEnd", "s2", reason="other"), hook("SessionStart", "s5", source="startup"))
    assert agents(store)["s5"] == a["s2"]  # a free student takes the next session


def test_after_a_restart_the_agent_is_the_same_and_the_loss_is_reported(claude, clock, store):
    feed(claude, clock, hook("SessionStart", source="startup"))
    again = ClaudeCode(store, b"k" * 32)
    again.restarted(clock.now)
    feed(again, clock, hook("UserPromptSubmit"))
    kinds = queued(store)
    assert [e["type"] for e in kinds] == ["agent.registered", "session.started", "events.lost", "turn.started"]
    assert kinds[-1]["agent_id"] == kinds[0]["agent_id"]


# The check: claude agents --json

def listed(session="s1", **fields):
    return {"pid": 1, "cwd": "hunter2", "kind": "interactive", "sessionId": session, "name": "hunter2", "status": "busy", **fields}


def test_a_check_after_a_quiet_minute(claude, clock, store):
    feed(claude, clock, hook("SessionStart", source="startup"))
    assert claude.quiet(clock.now + 59) == []
    before = claude.begin_check(clock.now + 60)
    claude.checked([listed()], before, clock.now + 61)
    e = queued(store)[-1]
    assert (e["type"], e["payload"], e["source"]) == ("agent.checked", {"process": "alive", "activity": "busy", "waiting_for": None, "as_of_sequence": 2},
                                                       {"mechanism": "check", "name": "claude agents --json"})
    assert claude.quiet(clock.now + 62) == [] and "hunter2" not in json.dumps(queued(store))


@pytest.mark.parametrize("found,expected", [
    ([], ("gone", "unknown", None)), ([listed("other")], ("gone", "unknown", None)), ([listed(pid=None)], ("gone", "unknown", None)),
    ([listed(status="idle")], ("alive", "idle", None)), ([listed(status="waiting", waitingFor="permission prompt")], ("alive", "waiting", "permission")),
    ([listed(status="waiting", waitingFor="hunter2")], ("alive", "waiting", "other")), ([listed(status="new word")], ("alive", "unknown", None))])
def test_what_a_check_says(claude, clock, store, found, expected):
    feed(claude, clock, hook("SessionStart", source="startup"))
    claude.checked(found, claude.begin_check(clock.now + 60), clock.now + 61)
    p = queued(store)[-1]["payload"]
    assert (p["process"], p["activity"], p["waiting_for"]) == expected


def test_a_check_that_was_overtaken_is_thrown_away(claude, clock, store):
    feed(claude, clock, hook("SessionStart", source="startup"))
    before = claude.begin_check(clock.now + 60)
    feed(claude, clock, hook("UserPromptSubmit"))
    claude.checked([], before, clock.now + 61)
    assert queued(store)[-1]["type"] == "turn.started"


def test_a_session_that_vanished_is_not_checked_again(claude, clock, store):
    feed(claude, clock, hook("SessionStart", source="startup"))
    claude.checked([], claude.begin_check(clock.now + 60), clock.now + 61)
    assert claude.quiet(clock.now + 999) == []


def test_after_a_reconnection_only_quiet_sessions_are_checked(claude, clock, store):
    feed(claude, clock, hook("SessionStart", source="startup"))
    claude.check_soon(clock.now + 5)
    assert claude.quiet(clock.now + 5) == []
    claude.check_soon(clock.now + 11)
    assert claude.quiet(clock.now + 11) == ["s1"]


def test_a_stop_without_background_work_ends_every_helper(claude, clock, store):
    feed(claude, clock, hook("SubagentStart", agent_id="h2", agent_type="Explore"),
         use("PostToolUse", tool="Agent", tool_response={"status": "async_launched", "agentId": "h2"}), hook("Stop", background_tasks=[]),
         hook("SubagentStop", agent_id="h2", agent_type="Explore"))
    assert brief(store)[-1] == "turn.ended"
