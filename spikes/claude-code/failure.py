#!/usr/bin/env python3
"""SPIKE, not product code. crash: kill our own claude process mid-command. dead: hooks point at a port nobody listens on."""
import json, os, subprocess, sys, time
mode = sys.argv[1]; sys.argv = ["run.py", "observe"]; here = os.path.dirname(os.path.abspath(__file__)); C = os.environ["CLAUDE"]
exec(open(here + "/run.py").read().split("STEPS =")[0])
def cmd(prompt, s): return [C, "-p", prompt, "--model", "haiku", "--settings", s, "--setting-sources", "project", "--strict-mcp-config", "--allowedTools", "Bash", "--output-format", "json"]
if mode == "crash":
    p = subprocess.Popen(cmd("Run Bash `sleep 20; echo x`, then reply DONE.", settings()), cwd=run + "/work", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    while not any(e["event"] == "PreToolUse" for e in evs()): time.sleep(0.1)
    time.sleep(1.5); look = lambda: [s.get("status") for s in json.loads(subprocess.run([C, "agents", "--json"], capture_output=True, text=True).stdout) if s.get("pid") == p.pid]
    print("listed while working:", look()); p.kill(); p.wait(); time.sleep(4); print("listed after kill:", look()); print("events:", [e["event"] for e in evs()])
else:
    h = {e: [{"hooks": [{"type": "http", "url": "http://127.0.0.1:9/x", "timeout": 5}]}] for e in ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop")}
    t = time.time(); r = subprocess.run(cmd("Run Bash `echo x`, then reply DONE.", json.dumps({"hooks": h})), cwd=run + "/work", capture_output=True, text=True, timeout=100)
    print(f"dead connector: exit {r.returncode}, {time.time()-t:.1f}s,", '"result":"DONE' in r.stdout)
