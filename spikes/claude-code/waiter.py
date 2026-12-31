#!/usr/bin/env python3
"""SPIKE, not product code. asyncRewake hook on Stop: waits for control/talk, then exits 2 to wake the idle session."""
import json, os, sys, time
run = sys.argv[1]; talk = os.path.join(run, "control", "talk"); lock = os.path.join(run, "waiter.pid")
json.load(sys.stdin)
open(lock, "w").write(str(os.getpid()))
while time.sleep(0.1) is None:
    if open(lock).read() != str(os.getpid()): sys.exit(0)   # a newer waiter took over
    if os.path.exists(talk):
        text = open(talk).read(); os.remove(talk)
        with open(os.path.join(run, "events.jsonl"), "a") as f: f.write(json.dumps({"t": time.time(), "event": "TALK_SENT"}) + "\n")
        print(text, file=sys.stderr); sys.exit(2)
