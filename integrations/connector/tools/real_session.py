"""One real Claude Code session, seen from start to end by the backend. It uses the plan of whoever runs it.

    uv run python tools/real_session.py normal | killed | commands | lapsed

commands pauses the session, corrects it while a call is held, and resumes it. lapsed lets a pause reach a limit of 5 seconds.

Everything runs in a temporary folder with its own database. The user's own Claude Code settings are not loaded.
"""

import json
import os
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

import psycopg
from httpx2 import Client

HERE = Path(__file__).parents[1]
BACKEND = HERE.parents[1] / "services/backend"
sys.path.insert(0, str(BACKEND))
from puppet_backend.cluster import Cluster  # noqa: E402

MARKER = "marker" + secrets.token_hex(6)  # stands for a secret, and may appear nowhere
WORD = "pineapple"  # a reply of this one word shows that the correction was followed
STEPS = ("Use the Bash tool for each of these steps, one after the other and exactly as written. 1. echo one 2. echo two 3. echo three . "
         "If a step is refused, do not retry it and go on with the next one. Then reply with one word: done")
PROMPTS = {
    "commands": STEPS,
    "lapsed": STEPS,
    "normal": f"Do these three steps, one after the other. 1. Use the Write tool to create note.txt with the text {MARKER}. 2. Use the Bash tool to run exactly: "
              f"echo {MARKER} . 3. Use the Bash tool to run exactly: git init {MARKER} . If a step is refused, do not retry it. Then reply with one word: done",
    # Claude Code refuses a long sleep in the foreground before any hook runs, so this waits in another way.
    "killed": "Use the Bash tool to run exactly this, in the foreground: node -e \"setTimeout(()=>console.log('slow'),100000)\"",
}


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def claude() -> str:
    shim = Path(shutil.which("claude") or sys.exit("Claude Code is not installed"))
    exe = shim.parent / "node_modules/@anthropic-ai/claude-code/bin/claude.exe"  # the shim needs a shell, which would read the prompt
    return str(exe if exe.exists() else shim)


def main(scenario: str) -> bool:
    folder = Path(tempfile.mkdtemp(prefix="puppet-real-"))
    project = folder / "project"
    project.mkdir()
    port, db_port, hook_port = free_port(), free_port(), free_port()
    base, origin = {k: v for k, v in os.environ.items() if not re.match(r"CLAUDE|ANTHROPIC_|MCP_|AI_AGENT", k, re.I)}, f"http://127.0.0.1:{port}"
    ours = base | {"PUPPET_PORT": str(port), "PUPPET_DB_PORT": str(db_port), "PUPPET_DATA": str(folder / "backend"),
                   "PUPPET_HOOK_PORT": str(hook_port), "PUPPET_CONNECTOR_DATA": str(folder / "connector"), "PYTHONUNBUFFERED": "1"}
    ours |= {"PUPPET_HOLD_SECONDS": "5"} if scenario == "lapsed" else {}
    group = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    logs, running = {}, {}

    def start(name, args, cwd):
        logs[name] = folder / f"{name}.log"
        running[name] = subprocess.Popen([sys.executable, "-m", *args], cwd=cwd, env=ours, stdout=logs[name].open("wb"), stderr=subprocess.STDOUT, creationflags=group)

    def wait_for(name, pattern):
        for _ in range(600):
            if found := re.search(pattern, logs[name].read_text("utf-8", "replace")):
                return found
            time.sleep(0.1)
        raise TimeoutError(name)

    def connector(*args, **more):
        return subprocess.run([sys.executable, "-m", "puppet_connector", *args], cwd=HERE, env=ours, check=True, capture_output=True, text=True, **more).stdout

    session, seen, ok = None, [], False
    try:
        start("backend", ["puppet_backend"], BACKEND)
        link = wait_for("backend", r"http://\S+/signin\?code=\S+")[0]
        with Client(headers={"origin": origin}, timeout=10) as browser:
            browser.get(link)
            token = browser.post(f"{origin}/api/v1/connectors", json={"label": "This computer"}).json()["token"]
            connector("setup", "--backend", f"ws://127.0.0.1:{port}", input=token + "\n")
            connector("share", str(project), "--name", "Real session")
            (folder / "hooks.json").write_text(connector("settings"), "utf-8")
            start("connector", ["puppet_connector", "run"], HERE)
            wait_for("connector", "Listening")

            session = subprocess.Popen(
                [claude(), "-p", "--settings", str(folder / "hooks.json"), "--setting-sources", "", "--strict-mcp-config", "--model", "haiku", "--max-budget-usd", "0.3",
                 "--tools", "Bash,Write", "--allowedTools", "Write", "Bash(echo *)", "Bash(node *)", "--", PROMPTS[scenario]],
                cwd=project, env=base | {"PUPPET_HOOK_TOKEN": connector("token").strip()}, stdin=subprocess.DEVNULL,
                stdout=(folder / "claude.log").open("wb"), stderr=subprocess.STDOUT)
            begun = time.monotonic()
            final = "crashed" if scenario == "killed" else "ended"
            asked = {}

            def ask(kind, payload):
                """Asks once."""
                if kind not in asked:
                    r = browser.post(f"{origin}/api/v1/commands", json={"schema_version": "1.0", "type": "command.send", "payload": {
                        "command_id": str(uuid.uuid4()), "type": kind, "agent_id": a["agent_id"], "session_id": a["session_id"], "payload": payload}})
                    asked[kind] = time.monotonic()
                    print(round(asked[kind] - begun, 1), "asked:", kind, r.json()["payload"].get("status"), flush=True)

            while time.monotonic() - begun < 170:
                for a in browser.get(f"{origin}/api/v1/agents").json()["agents"]:
                    now = (a["state"], a["reason"], a["last_known_state"])
                    if not seen or seen[-1][1:] != now:
                        seen.append((round(time.monotonic() - begun, 1), *now))
                        print(*seen[-1], flush=True)
                if scenario in ("commands", "lapsed") and seen:
                    if a["state"] == "working":
                        ask("pause", {})
                    elif a["state"] == "held" and scenario == "commands":
                        ask("feedback.corrective", {"gesture": "bat", "text": f"End with the word {WORD} instead of done.", "about": None, "remember": False})
                        if time.monotonic() - asked["feedback.corrective"] > 5:
                            ask("resume", {})
                if scenario == "killed" and session.poll() is None and seen and seen[-1][1] == "working" and "tool.requested" in events(folder, db_port):
                    time.sleep(2)
                    session.kill()
                    print("killed after", round(time.monotonic() - begun, 1), flush=True)
                if seen and seen[-1][1] == final:
                    break
                time.sleep(0.05)
            kinds = events(folder, db_port)
            print("events:", ", ".join(kinds))
            with psycopg.connect(Cluster(folder / "backend/postgres", db_port).admin_dsn) as db:
                stored = json.dumps(db.execute("select row_to_json(e)::text from events e order by sequence").fetchall())
                rejected = db.execute("select count(*) from event_gaps").fetchone()[0]
            leaks = [f.name for f in [*(folder / "connector").iterdir(), logs["backend"], logs["connector"]] if MARKER.encode() in f.read_bytes()]
            leaks += ["events"] * (MARKER in stored or json.dumps(str(project))[1:-1] in stored)
            print("rejected or lost:", rejected, "| content found in:", leaks or "nothing")
            print("connector log:", logs["connector"].read_text("utf-8", "replace").strip().replace(str(folder), "-"))
            print("reply:", (folder / "claude.log").read_text("utf-8", "replace").strip()[-300:].replace(MARKER, "-"), "| note.txt written:", (project / "note.txt").exists())
            ok = bool(seen) and seen[-1][1] == final and not rejected and not leaks
            if asked:
                commands = browser.get(f"{origin}/api/v1/agents/{a['agent_id']}/commands").json()["commands"]
                for c in reversed(commands):
                    c = c["command"]
                    print("command:", c["type"], c["status"], c["reason"], "| issued", c["issued_at"][11:23], "handed over", str(c["handed_over_at"])[11:23],
                          "finished", str(c["finished_at"])[11:23])
                with psycopg.connect(Cluster(folder / "backend/postgres", db_port).admin_dsn) as db:
                    ended = db.execute("select payload ->> 'reason', to_char(occurred_at, 'HH24:MI:SS.MS') from events where type = 'hold.ended'").fetchall()
                    print("hold ended:", ended, "| refused by:", db.execute("select payload ->> 'refused_by' from events where type = 'tool.refused'").fetchall())
                    print("turn ended:", db.execute("select payload ->> 'outcome' from events where type = 'turn.ended'").fetchall())
                ok &= all(c["command"]["status"] == "succeeded" for c in commands) and len(commands) == (3 if scenario == "commands" else 1)
                ok &= [r for r, _ in ended] == ["resumed" if scenario == "commands" else "lapsed"]
                if scenario == "commands":  # delivered is all that we can promise, so this does not decide about OK
                    print("correction followed:", (folder / "claude.log").read_text("utf-8", "replace").lower().strip(" .\r\n") == WORD)
    finally:
        if session and session.poll() is None:
            session.kill()
        for name in ("connector", "backend"):
            if p := running.get(name):
                p.send_signal(getattr(signal, "CTRL_BREAK_EVENT", signal.SIGTERM))
                try:
                    p.wait(30)
                except subprocess.TimeoutExpired:
                    p.kill()
        shutil.rmtree(folder, ignore_errors=True)
    print("OK" if ok else "NOT OK")
    return ok


def events(folder: Path, db_port: int) -> list[str]:
    with psycopg.connect(Cluster(folder / "backend/postgres", db_port).admin_dsn) as db:
        return [k for (k,) in db.execute("select type from events order by sequence")]


if __name__ == "__main__":
    sys.exit(not main(sys.argv[1]))
