#!/usr/bin/env python3
"""SPIKE, not product code. Drives an app-server we own: status, steer, interrupt, continue. Usage: CODEX=<binary> app_server.py"""
import json, os, queue, subprocess, threading, time
here = os.path.dirname(os.path.abspath(__file__)); run = f"{here}/runs/app-{int(time.time())}"; os.makedirs(run + "/work")
p = subprocess.Popen([os.environ["CODEX"], "app-server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(run + "/err.txt", "w"), text=True, cwd=run + "/work")
t0 = time.time(); q = queue.Queue(); n = [0]; msgs = []
def rd():
    for l in p.stdout:
        try: m = json.loads(l)
        except ValueError: continue
        m["_t"] = time.time() - t0; msgs.append(m); q.put(m)
threading.Thread(target=rd, daemon=True).start()
def call(method, params, lim=30):
    n[0] += 1; i = n[0]; s = time.time(); p.stdin.write(json.dumps({"id": i, "method": method, "params": params}) + "\n"); p.stdin.flush()
    while time.time() - s < lim:
        for m in list(msgs):
            if m.get("id") == i and "method" not in m:
                print(f"{m['_t']:6.1f}s {method} -> {'ERROR ' + json.dumps(m['error'])[:200] if 'error' in m else 'ok'} ({(time.time()-s)*1000:.0f} ms)"); return m.get("result") or {}
        time.sleep(0.02)
    print(method, "TIMEOUT"); return {}
def until(f, lim=60):
    s = time.time()
    while time.time() - s < lim:
        for m in list(msgs):
            if f(m): return m
        time.sleep(0.05)
done = lambda tid: (lambda m: m.get("method") == "turn/completed" and m["params"]["turn"]["id"] == tid)
item = lambda tid: (lambda m: m.get("method") == "item/started" and m["params"].get("turnId") == tid and m["params"]["item"].get("type") == "commandExecution")
def text(tid): return " ".join(m["params"]["item"].get("text", "") for m in msgs if m.get("method") == "item/completed" and m["params"].get("turnId") == tid and m["params"]["item"].get("type") == "agentMessage")
try:
    call("initialize", {"clientInfo": {"name": "pm_spike", "title": "pm spike", "version": "0"}}); p.stdin.write('{"method":"initialized"}\n'); p.stdin.flush()
    th = call("thread/start", {"cwd": run + "/work", "ephemeral": True, "approvalPolicy": "never", "sandbox": "read-only"})["thread"]["id"]
    inp = lambda s: [{"type": "text", "text": s}]
    a = call("turn/start", {"threadId": th, "effort": "low", "input": inp("Run `sleep 4; echo s1`, then `echo s2`, as two separate commands. Then reply with one line that lists the outputs.")})["turn"]["id"]
    print("saw command start:", bool(until(item(a)))); call("turn/steer", {"threadId": th, "expectedTurnId": a, "input": inp("Correction: list the outputs in reverse order.")})
    print("steered turn:", until(done(a))["params"]["turn"]["status"], "|", text(a)[:200])
    b = call("turn/start", {"threadId": th, "effort": "low", "input": inp("Run `sleep 30; echo late`.")})["turn"]["id"]
    until(item(b)); call("turn/interrupt", {"threadId": th, "turnId": b}); d = until(done(b)); print("interrupted turn:", d["params"]["turn"]["status"])
    c = call("turn/start", {"threadId": th, "effort": "low", "input": inp("Reply with one word: READY")})["turn"]["id"]; print("after interrupt:", until(done(c))["params"]["turn"]["status"], "|", text(c)[:80])
    print("status changes:", [(round(m["_t"], 1), m["params"]["status"]) for m in msgs if m.get("method") == "thread/status/changed"])
    print("notification types:", sorted({m["method"] for m in msgs if "method" in m}))
finally: p.kill(); print("stderr:", open(run + "/err.txt").read()[-400:])
