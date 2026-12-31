#!/usr/bin/env python3
"""SPIKE, not product code. Usage: CLAUDE=<binary> run.py observe|pause|feedback|stop"""
import json, os, subprocess, sys, threading, time
here = os.path.dirname(os.path.abspath(__file__))
name = sys.argv[1]; run = os.path.join(here, "runs", f"{name}-{int(time.time())}-{os.getpid()}"); os.makedirs(run + "/control"); os.makedirs(run + "/work")
EVENTS = ["SessionStart","UserPromptSubmit","PreToolUse","PermissionRequest","PermissionDenied","PostToolUse","PostToolUseFailure","PostToolBatch",
          "Notification","SubagentStart","SubagentStop","Stop","StopFailure","Interrupt","SessionEnd"]
def settings(rewake=False):
    h = {e: [{"hooks": [{"type": "command", "command": "python3", "args": [here + "/hook.py", run], "timeout": 900}]}] for e in EVENTS}
    if rewake: h["Stop"].append({"hooks": [{"type": "command", "command": "python3", "args": [here + "/waiter.py", run], "asyncRewake": True, "timeout": 600}]})
    path = run + "/settings.json"; json.dump({"hooks": h}, open(path, "w")); return path
def put(f, text=""): open(f"{run}/control/{f}", "w").write(text)
def evs(): 
    try: return [json.loads(l) for l in open(run + "/events.jsonl")]
    except FileNotFoundError: return []
STEPS = "Run these five Bash commands as five separate, sequential tool calls, one per step, never in parallel: `echo s1`, `echo s2`, `echo s3`, `echo s4`, `echo s5`. Then reply with one short line."
PROMPT = {"observe": "Do these in order, one tool call at a time: Bash `echo hello`; Bash `ls /does-not-exist`; use the Agent tool with an Explore subagent to answer 'what is 2+2' without using tools. Then reply DONE.",
          "pause": STEPS, "feedback": STEPS, "stop": STEPS}[name]
def driver():
    want = lambda n: sum(e["event"] == "PostToolUse" for e in evs()) >= n
    if name == "observe": return
    while not want(1): time.sleep(0.05)
    if name == "pause":
        put("pause"); time.sleep(20); os.remove(run + "/control/pause")
    if name == "feedback": put("feedback", "Feedback from the user, sent through their supervision tool: they would like the final reply to end with the word PINEAPPLE.")
    if name == "stop": put("stop")
threading.Thread(target=driver, daemon=True).start()
r = subprocess.run([os.environ["CLAUDE"], "-p", PROMPT, "--model", "haiku", "--settings", settings(), "--setting-sources", "project",
    "--strict-mcp-config", "--allowedTools", "Bash(echo *)", "Bash(ls *)", "Agent", "--output-format", "json"], cwd=run + "/work", capture_output=True, text=True, timeout=400)
open(run + "/out.json", "w").write(r.stdout + r.stderr)
E = evs(); t0 = E[0]["t"] if E else 0
for e in E: print(f'{e["t"]-t0:7.2f}s {e["event"]:<20}', {k: v for k, v in e.items() if k in ("tool","source","reason","ntype","error","duration_ms","agent_id","sock") and v})
try:
    o = json.loads(r.stdout); o = o[-1] if isinstance(o, list) else o
    print("RESULT:", {k: o.get(k) for k in ("subtype","result","stop_reason","terminal_reason","num_turns","total_cost_usd")})
except Exception: print("RAW", r.returncode, r.stdout[-600:], r.stderr[-600:])
if name == "observe":
    print("PAYLOAD KEYS"); seen = {}
    for e in E: seen.setdefault(e["event"], set()).update(e.get("keys", []))
    for k, v in seen.items(): print(" ", k, sorted(v))
