#!/usr/bin/env python3
"""SPIKE, not product code. One hook that observes, holds, corrects, denies or stops.
Usage: hook.py <run-dir>. Control is by files in <run-dir>/control."""
import json, os, sys, time
run = sys.argv[1]
ctl = os.path.join(run, "control")
d = json.load(sys.stdin)
ev = d.get("hook_event_name")

def log(**k):
    with open(os.path.join(run, "events.jsonl"), "a") as f:
        f.write(json.dumps({"t": time.time(), **k}) + "\n")

log(event=ev, keys=sorted(d), tool=d.get("tool_name"), tool_use_id=d.get("tool_use_id"),
    session=d.get("session_id"), agent_id=d.get("agent_id"), source=d.get("source"), reason=d.get("reason"),
    ntype=d.get("notification_type"), last=(d.get("last_assistant_message") or "")[:200], error=(d.get("error") or "")[:80], duration_ms=d.get("duration_ms"),
    sock=bool(os.environ.get("CLAUDE_CODE_MESSAGING_SOCKET")), tok=bool(os.environ.get("CLAUDE_CODE_MESSAGING_TOKEN")))
p = lambda n: os.path.join(ctl, n)

if ev == "PreToolUse":
    if os.path.exists(p("pause")):
        log(event="HOLD_START")
        while os.path.exists(p("pause")): time.sleep(0.1)
        log(event="HOLD_END")
    if os.path.exists(p("stop")):
        os.remove(p("stop")); log(event="STOP_SENT")
        print(json.dumps({"continue": False, "stopReason": "Stopped by supervisor",
            "hookSpecificOutput": {"hookEventName": ev, "permissionDecision": "deny",
                                   "permissionDecisionReason": "Stopped by supervisor"}}))
elif ev == "PostToolUse" and os.path.exists(p("feedback")):
    text = open(p("feedback")).read(); os.remove(p("feedback")); log(event="FEEDBACK_SENT")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": ev, "additionalContext": text}}))
