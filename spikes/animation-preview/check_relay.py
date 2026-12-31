"""Offline smoke test with an isolated home, fake Claude roster and loopback HTTP."""
import http.client, json, os, subprocess, sys, tempfile, time
from pathlib import Path

here = Path(__file__).resolve().parent
presence = here.parent / "presence"


def api(route, **body):
    conn = http.client.HTTPConnection("127.0.0.1", 5185, timeout=4)
    conn.request("POST" if body else "GET", "/api/" + route, json.dumps(body) if body else None,
                 {"Content-Type": "application/json"})
    response = conn.getresponse()
    data = json.loads(response.read())
    conn.close()
    assert response.status == 200, data
    return data


def hook(event):
    start = time.monotonic()
    out = subprocess.check_output([sys.executable, presence / "hook.py"], env=env, text=True,
                                  input=json.dumps({"session_id": "abc", "hook_event_name": event}))
    print(event, round(time.monotonic()-start, 3), out or "silent")
    return json.loads(out) if out else None


with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    env = dict(os.environ, HOME=tmp, PM_SIDE="developer-1", PM_NAMES="", PM_PORT="5185", PM_RELAY=tmp, PM_OFFLINE="1",
               PATH=tmp + os.pathsep + os.environ["PATH"])
    fake = root / "claude"
    rows = [{"name": "Ada", "sessionId": "abc", "cwd": str(here), "status": "idle", "pid": -1}]
    fake.write_text("#!/bin/sh\ncat <<'EOF'\n" + json.dumps(rows) + "\nEOF\n")
    fake.chmod(0o700)
    server = None
    if "--memory" in sys.argv:
        import io
        os.environ.update(env, PM_ROOM_KEY="test", PM_ACCEPT_FROM_FRIENDS="1")
        import serve
        def api(route, **body):
            payload = json.dumps(body).encode() if body else b""
            method = "POST" if body else "GET"
            raw = f"{method} /api/{route} HTTP/1.0\r\nContent-Type: application/json\r\nContent-Length: {len(payload)}\r\n\r\n".encode()
            out = io.BytesIO()
            class Stream:
                def makefile(self,*args): return io.BytesIO(raw+payload)
                def sendall(self,b): out.write(b)
            serve.Handler(Stream(), ("127.0.0.1",5185), None)
            return json.loads(out.getvalue().split(b"\r\n\r\n")[1])
    else:
        server = subprocess.Popen([sys.executable, here / "serve.py"], env=env, stdout=subprocess.PIPE)
    try:
        if server:
            print(server.stdout.readline())
        assert api("agents")["agents"][0]["id"] == "local-abc"
        for event in ("PostToolUse", "UserPromptSubmit", "Stop"):
            mid = api("talk", agent="local-abc", text="hello")["id"]
            assert api("messages")["messages"][-1]["state"] == "Queued"
            output = hook(event)
            if event == "Stop":
                assert output["decision"] == "block" and mid in output["reason"]
            else:
                assert mid in output["hookSpecificOutput"]["additionalContext"]
            assert hook(event) is None
            assert api("messages")["messages"][-1]["state"] == "Delivered"
        subprocess.run([sys.executable, presence / "reply.py", "--id", mid, "done"], env=env, check=True)
        reply = json.loads((root / "replies.jsonl").read_text())
        assert reply["id"] == mid and reply["from"] == "Ada"
        last = api("messages")["messages"][-1]
        print(reply, last)
        assert last["state"] == "Answered"
    finally:
        if server:
            server.terminate()
            server.wait()

    if server:
        sys.exit(0)
    def incoming(rows):
        blob = serve.seal("\n".join(map(json.dumps,rows)))
        serve.talk_file = lambda name: blob
        serve.pull_talk()
    rows = [dict(id=f"friend{i}",at=int(time.time()*1000),to="Ada",text="hello") for i in range(12)]
    os.environ["PM_ACCEPT_FROM_FRIENDS"]="0"
    incoming(rows[:1])
    assert len(serve.messages()) == 3
    os.environ["PM_ACCEPT_FROM_FRIENDS"]="1"
    incoming(rows)
    incoming(rows)
    assert len(serve.messages()) == 13
    assert serve.read_lines("replies.jsonl")[-1]["text"].startswith("Too many")
    assert hook("Stop")["reason"].count("Message from Developer 2") == 3
    subprocess.run([sys.executable,presence/"reply.py","--id","friend1","ok"],check=True)
    serve.forward_replies()
    assert any(m.get("request")=="friend1" and m["kind"]=="reply" for m in serve.OUTBOX)
    assert any(m.get("request")=="friend2" and m["kind"]=="delivered" for m in serve.OUTBOX)
    print("friend checks passed")
    serve.REMOTE["agents"] = [{"name": "Bob", "id": "remote-bob"}]
    mid = api("talk", agent="remote-bob", text="hello")["id"]
    assert api("messages")["messages"][-1]["state"] == "Waiting to send"
    serve.append("published.jsonl", {"id": mid})
    assert api("messages")["messages"][-1]["state"] == "Sent"
    incoming([dict(id="receipt", kind="delivered", request=mid)])
    assert api("messages")["messages"][-1]["state"] == "Delivered"
    incoming([{"id": "answer", "kind": "reply", "request": mid, "from": "Bob", "text": "hi"}])
    assert api("messages")["messages"][-1]["state"] == "Answered"
    print("remote status checks passed")
