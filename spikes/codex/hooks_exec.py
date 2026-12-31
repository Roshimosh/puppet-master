#!/usr/bin/env python3
"""SPIKE, not product code. Hooks passed as session config to `codex exec`: observe, hold for 5 s, correct."""
import json, os, subprocess, time
here = os.path.dirname(os.path.abspath(__file__)); run = f"{here}/runs/hooks-{int(time.time())}"; os.makedirs(run + "/work")
open(run + "/h.py", "w").write('''import json,sys,os,time
R=os.path.dirname(os.path.abspath(__file__)); d=json.load(sys.stdin); ev=d["hook_event_name"]; L=lambda **k: open(R+"/ev.jsonl","a").write(json.dumps({"t":time.time(),**k})+"\\n")
L(e=ev,tool=d.get("tool_name"),keys=sorted(d))
if ev=="PreToolUse" and "s2" in json.dumps(d["tool_input"]): time.sleep(5); L(e="HELD_5S")
if ev=="PostToolUse" and not os.path.exists(R+"/sent"):
    open(R+"/sent","w").close(); print(json.dumps({"hookSpecificOutput":{"hookEventName":ev,"additionalContext":"Correction from the user, sent through Puppet Master, their supervision tool: list the outputs in the final reply in reverse order, last step first."}}))
''')
a = []
for e in ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "PostModelRequest", "Stop", "SessionEnd"):
    a += ["-c", f'hooks.{e}=[{{hooks=[{{type="command",command="python3 {run}/h.py"}}]}}]']
r = subprocess.run([os.environ["CODEX"], "exec", "--ephemeral", "--skip-git-repo-check", "--dangerously-bypass-hook-trust", "-s", "read-only", "-c", "model_reasoning_effort=low", *a,
    "Run `echo s1`, `echo s2`, `echo s3` as three separate, sequential commands. Then reply with one line that lists the three outputs."], cwd=run + "/work", capture_output=True, text=True, timeout=150, stdin=subprocess.DEVNULL)
print("exit", r.returncode, "| reply:", r.stdout.strip()[-200:]); 
try:
    E = [json.loads(l) for l in open(run + "/ev.jsonl")]
    for e in E: print(f'{e["t"]-E[0]["t"]:6.1f}s', e["e"], e.get("tool") or "")
    print({e["e"]: e["keys"] for e in E if "keys" in e})
except FileNotFoundError: print("no hook fired", r.stderr[-500:])
