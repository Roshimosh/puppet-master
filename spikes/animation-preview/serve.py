"""SPIKE. Local-only server for the preview. Usage: python3 serve.py

/api/agents lists the real sessions working on this project:
- Claude Code sessions on this computer, from `claude agents --json`, limited to this
  repository and its worktrees. Nothing else about them is read.
- Developer 2's sessions on the other computer, which cannot be seen directly. They are
  inferred from what they push to GitHub: the newest commit and handoff notes per role.
"""
import json, os, re, subprocess, tempfile, threading, time, uuid
from functools import partial
from glob import glob
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PROJECT_PREFIX = str(REPO)  # also matches the simulator's worktree, puppet-master-simulator
CLAUDE = next(iter(sorted(glob(os.path.expanduser("~/.vscode/extensions/anthropic.claude-code-*/resources/native-binary/claude")), reverse=True)), "claude")
REMOTE = {"at": 0, "agents": []}
# What each local session does, where its own work lives. The session named "Backend session" was reassigned to the simulator.
ROLES = {"session manager": ("Game manager", None), "Backend session": ("Simulator", "origin/simulator/s0-planning")}


def run(*args, cwd=REPO, timeout=10):
    try:
        return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""


def ancestors():
    pids, p = set(), os.getpid()
    while p > 1:
        pids.add(p)
        out = run("ps", "-o", "ppid=", "-p", str(p)).strip()
        p = int(out) if out.isdigit() else 1
    return pids


SELF = ancestors()


def local_agents():
    try:
        rows = json.loads(run(CLAUDE, "agents", "--json") or "[]")
    except ValueError:
        rows = []
    out = []
    for a in rows:
        cwd = a.get("cwd", "")
        if not cwd.startswith(PROJECT_PREFIX):
            continue
        role, ref = ROLES.get(a.get("name"), ("Claude Code session", None))
        branch = ref.replace("origin/", "") if ref else run("git", "branch", "--show-current", cwd=cwd).strip()
        last = run("git", "log", "-1", "--format=%ct|%s", *([ref] if ref else []), cwd=cwd).strip().split("|", 1)
        out.append({
            "id": f"local-{a.get('pid')}", "name": a.get("name") or "Claude Code", "where": "This computer, live",
            "status": a.get("status", "unknown"), "kind": a.get("kind"), "startedAt": a.get("startedAt"),
            "self": a.get("pid") in SELF, "role": role, "branch": branch, "folder": Path(cwd).name,
            "lastCommit": {"at": int(last[0]) * 1000, "subject": last[1]} if len(last) == 2 and last[0].isdigit() else None,
        })
    return out


def refresh_remote():
    run("git", "fetch", "-q", "origin", timeout=40)
    log = run("git", "log", "--since=6 hours ago", "--format=%H|%ct|%s", "--name-only", "--remotes=origin/backend*")
    roles, current = {}, None
    for line in log.splitlines():
        m = re.match(r"^([0-9a-f]{40})\|(\d+)\|(.*)$", line)
        if m:
            current = {"sha": m[1], "at": int(m[2]) * 1000, "subject": m[3]}
            roles.setdefault("Backend manager", current)  # newest commit is the manager's
            continue
        if current and line.startswith("docs/handoffs/backend/"):
            text = run("git", "show", f"{current['sha']}:{line}")
            role = re.search(r"Developer 2,? (?:phase zero )?(worker [A-Z])", text, re.I)
            title = (re.search(r"^# (?:Handoff: )?(.+)$", text, re.M) or [None, ""])[1]
            key = ("Worker " + role[1][-1].upper()) if role else "Backend manager"
            if key not in roles or roles[key].get("note") is None:
                roles[key] = {**current, "note": title} if key not in roles else {**roles[key], "note": roles[key].get("note") or title}
    REMOTE["agents"] = [{
        "id": f"remote-{k.replace(' ', '-').lower()}", "name": k, "role": "Backend" if k == "Backend manager" else "Backend worker", "where": "Developer 2's computer, seen through GitHub",
        "status": "working" if time.time() * 1000 - v["at"] < 15 * 60 * 1000 else "idle",
        "lastCommit": {"at": v["at"], "subject": v["subject"]}, "note": v.get("note"),
    } for k, v in roles.items()]
    REMOTE["at"] = time.time()


def remote_loop():
    while True:
        refresh_remote()
        time.sleep(60)


# Talking to the game manager. Messages typed to its robot are appended to inbox.jsonl, which that
# session watches. Its answers are appended to replies.jsonl and read back by the page. Both files stay
# on this computer, outside the repository.
RELAY = Path(tempfile.gettempdir()) / "puppet-master-preview"
RELAY.mkdir(exist_ok=True)
LOCK = threading.Lock()


def read_lines(name):
    try:
        return [json.loads(x) for x in (RELAY / name).read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


class Handler(SimpleHTTPRequestHandler):
    def send_json(self, data, code=200):
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        # Only this page may post: a JSON body from another site would need a preflight we never answer.
        if self.path != "/api/talk" or self.headers.get("Content-Type") != "application/json" or self.headers.get("Origin") not in (None, "http://127.0.0.1:5178"):
            return self.send_json({"error": "not allowed"}, 403)
        try:
            text = str(json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 4000)))["text"]).strip()[:1000]
        except (ValueError, KeyError, TypeError):
            return self.send_json({"error": "bad request"}, 400)
        if not text:
            return self.send_json({"error": "empty"}, 400)
        entry = {"id": uuid.uuid4().hex[:8], "at": int(time.time() * 1000), "text": text}
        with LOCK, open(RELAY / "inbox.jsonl", "a") as f:
            f.write(json.dumps(entry) + "\n")
        self.send_json(entry)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/replies":
            return self.send_json({"replies": read_lines("replies.jsonl")[-50:]})
        if self.path.split("?")[0] == "/api/agents":
            body = json.dumps({"agents": local_agents() + REMOTE["agents"], "remoteCheckedAt": REMOTE["at"] * 1000}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        super().do_GET()

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


threading.Thread(target=remote_loop, daemon=True).start()
print("http://127.0.0.1:5178", flush=True)
ThreadingHTTPServer(("127.0.0.1", 5178), partial(Handler, directory=HERE)).serve_forever()
