#!/usr/bin/env python3
"""SPIKE, not product code. Background (interactive-kind) session: observe idle, wake it through asyncRewake, read state from outside, stop it."""
import json, os, re, subprocess, sys, time
sys.argv = ["run.py", "observe"]; here = os.path.dirname(os.path.abspath(__file__))
src = open(here + "/run.py").read().split("STEPS =")[0]; exec(src)
C = os.environ["CLAUDE"]
def sh(*a): return subprocess.run([C, *a], cwd=run + "/work", capture_output=True, text=True, timeout=60)
r = sh("--bg", "--model", "haiku", "--settings", settings(True), "--setting-sources", "project", "--strict-mcp-config", "--name", "pm-spike", "Reply with the single word READY.")
print(r.stdout[:300], r.stderr[:300]); sid = re.search(r"backgrounded\W+([0-9a-f]{6,})", r.stdout); sid = sid.group(1)
def state():
    for s in json.loads(sh("agents", "--json", "--all").stdout):
        if s.get("id") == sid: return {k: s.get(k) for k in ("kind", "state", "status", "waitingFor")}
def wait_stop(n, lim=90):
    t = time.time()
    while time.time() - t < lim:
        if sum(e["event"] == "Stop" for e in evs()) >= n: return True
        time.sleep(0.2)
    return False
try:
    print("first turn finished:", wait_stop(1)); time.sleep(3); print("state when idle:", state())
    t = time.time(); put("talk", "Message from the user, sent through their supervision tool: please reply with the single word BANANA."); print("woke and finished another turn:", wait_stop(2), f"{time.time()-t:.1f}s")
    time.sleep(1); print("state after wake:", state())
    print("assistant's own final text per turn:", [e.get("last") for e in evs() if e["event"] == "Stop"])
finally:
    print("stop:", sh("stop", sid).stdout.strip()[:200]); time.sleep(3); print("state after stop:", state())
    print("rm:", sh("rm", sid).stdout.strip()[:200])
E = evs(); t0 = E[0]["t"]
for e in E: print(f'{e["t"]-t0:7.2f}s {e["event"]:<18}', e.get("reason") or e.get("ntype") or "")
