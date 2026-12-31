"""SPIKE. Local-only server for the preview. Usage: python3 serve.py

/api/agents lists the real sessions working on this project:
- Claude Code sessions on this computer, from `claude agents --json`, limited to this
  repository and its worktrees. Nothing else about them is read.
- Developer 2's sessions on the other computer, which cannot be seen directly. They are
  named in docs/plan/backend/agents.json and followed through their branches on GitHub.

Talking across the two computers goes through the shared branch "talk" on GitHub, because both
developers can already push there and nothing has to be put on the public internet. Each side
writes only its own two files, so the two never conflict:
  talk/<side>.roster.json      who is working on this side, with a one-line summary each
  talk/<side>.messages.jsonl   messages from this side to the other side's agents, and replies
Run it as `PM_SIDE=developer-2 python3 serve.py` on Developer 2's computer.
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
SIDE = os.environ.get("PM_SIDE", "developer-1")
OTHER = "developer-2" if SIDE == "developer-1" else "developer-1"
# Names to show for this side's sessions, for example PM_NAMES="backend session=Ada,git session=Miles".
NAMES = dict(x.split("=", 1) for x in os.environ.get("PM_NAMES", "").split(",") if "=" in x)
SIDE_NAME = {"developer-1": "Developer 1", "developer-2": "Developer 2"}
# Commits made by this server carry no one's personal details.
BOT = {"GIT_AUTHOR_NAME": "Puppet Master preview", "GIT_AUTHOR_EMAIL": "noreply@puppet-master.invalid",
       "GIT_COMMITTER_NAME": "Puppet Master preview", "GIT_COMMITTER_EMAIL": "noreply@puppet-master.invalid"}
# What each local session does, where its own work lives. The session named "Backend session" was reassigned to the simulator.
ROLES = {"session manager": ("Game manager", None), "Backend session": ("Simulator", "origin/simulator/s0-planning")}


def run(*args, cwd=REPO, timeout=10, stdin=None, env=None):
    try:
        return subprocess.run(args, cwd=cwd, capture_output=True, text=True, timeout=timeout, input=stdin,
                              env={**os.environ, **env} if env else None).stdout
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


WAITING = re.compile(r"until you|waiting (?:for|on) (?:you|your)|need(?:s)? (?:you|your)|your (?:answer|approval|call|decision)|type exactly|do you want|should I|would you like|which (?:one|option)", re.I)
PAUSED = re.compile(r"paused until ([^.]+)|(usage|plan) limit", re.I)


def plain(text, n=2, cap=260):
    """The first sentences of a message, without markdown, links or paths."""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"[`*_#>|]", "", text)
    text = re.sub(r"(?:/Users|/private|/var|~)/\S+", "a file", text)
    text = re.sub(r"\S+@\S+", "an address", text)
    text = re.sub(re.escape(Path.home().name), "the owner", text, flags=re.I)
    text = re.sub(r"\s+", " ", text).strip()
    out = " ".join(re.split(r"(?<=[.!?])\s+", text)[:n])
    return out if len(out) <= cap else out[:cap].rsplit(" ", 1)[0] + "…"


def last_words(cwd, session_id):
    """What a local session last said, from its own transcript: its last message to the user,
    and whether that message waits for an answer. Read on this computer only, shown only in this
    computer's page, and never written to the talk branch or anywhere else."""
    path = Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", cwd) / f"{session_id}.jsonl"
    try:
        with open(path, "rb") as f:
            f.seek(max(0, path.stat().st_size - 400_000))
            lines = f.read().decode("utf-8", "ignore").splitlines()
    except OSError:
        return None, False
    for line in reversed(lines):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        content = (d.get("message") or {}).get("content") if isinstance(d.get("message"), dict) else None
        if d.get("type") == "assistant" and isinstance(content, list):
            text = " ".join(x.get("text", "") for x in content if x.get("type") == "text").strip()
            if text:
                tail = text.strip().split("\n")[-1]
                return plain(text), bool(WAITING.search(plain(text, 3, 600) + " " + text[-600:]) or tail.rstrip().endswith("?"))
    return None, False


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
        role, ref = ROLES.get(a.get("name"), ("Claude Code session", None)) if SIDE == "developer-1" else ("Claude Code session", None)
        branch = ref.replace("origin/", "") if ref else run("git", "branch", "--show-current", cwd=cwd).strip()
        last = run("git", "log", "-1", "--format=%ct|%s", *([ref] if ref else []), cwd=cwd).strip().split("|", 1)  # one line
        said, asks = last_words(cwd, a.get("sessionId", ""))
        status = a.get("status", "unknown")
        if status == "idle" and asks:
            status = "waiting"
        out.append({
            "summary": said,
            "id": f"local-{a.get('pid')}", "name": a.get("name") or "Claude Code", "where": "This computer, live",
            "status": status, "kind": a.get("kind"), "startedAt": a.get("startedAt"),
            "self": a.get("pid") in SELF, "display": NAMES.get(a.get("name")) or (("Game manager" if a.get("pid") in SELF else "Simulator" if a.get("name") == "Backend session" else None) if SIDE == "developer-1" else None), "role": role, "branch": branch, "folder": Path(cwd).name,
            "lastCommit": {"at": int(last[0]) * 1000, "subject": last[1]} if len(last) == 2 and last[0].isdigit() else None,
        })
    return out


def refresh_remote():
    """Developer 2's agents, named in docs/plan/backend/agents.json, which their side keeps by hand.
    The list gives names and roles only. Whether an active agent is working is guessed from how
    recently its branch was committed to."""
    run("git", "fetch", "-q", "origin", timeout=40)
    names = run("git", "show", "origin/backend:docs/plan/backend/agents.json") or run("git", "show", "origin/main:docs/plan/backend/agents.json")
    try:
        listed = json.loads(names)["agents"]
    except (ValueError, KeyError, TypeError):
        listed = []
    agents = []
    for a in listed:
        last = run("git", "log", "-1", "--format=%ct|%s", f"origin/{a['branch']}").strip().split("|", 1) if a.get("branch") else []
        commit = {"at": int(last[0]) * 1000, "subject": last[1]} if len(last) == 2 and last[0].isdigit() else None
        fresh = commit and time.time() * 1000 - commit["at"] < 15 * 60 * 1000
        status = "finished" if a.get("status") == "finished" else "working" if fresh else "idle"
        summary = None
        if a.get("status") == "finished":
            summary = f"I finished my part: {a.get('role', 'my task').lower()}."
        elif a.get("branch"):
            ref = f"origin/{a['branch']}"
            # Newest first by commit, since the backend's file names do not all sort by time.
            notes = [Path(x).name for x in run("git", "log", "-n", "20", "--name-only", "--diff-filter=A", "--format=", ref, "--", "docs/handoffs/backend").split() if x.endswith(".md")][::-1]
            merge_log = run("git", "show", f"{ref}:docs/plan/backend/merge-log.md")
            if "merge" in a.get("role", "").lower() and merge_log.strip():
                rows = [l for l in merge_log.splitlines() if l.startswith("|") and not set(l) <= set("|-: ")]
                summary = "Last in my merge log: " + plain(" ".join(c.strip() for c in rows[-1].strip("|").split("|") if c.strip()), 1) if len(rows) > 1 else None
            elif notes:
                note = run("git", "show", f"{ref}:docs/handoffs/backend/{notes[-1]}")
                title = (re.search(r"^# (?:Handoff: )?(.+)$", note, re.M) or [None, ""])[1]
                body = [p for p in re.split(r"\n\s*\n", note) if p.strip() and not p.lstrip().startswith(("#", "-", "|"))]
                summary = f"My latest note: {title[0].lower() + title[1:] if title else 'no title'}. " + (plain(body[0], 1) if body else "")
            pause = PAUSED.search(run("git", "show", f"{ref}:docs/handoffs/backend/{notes[-1]}") if notes else "")
            if pause and status != "finished":
                status = "waiting"
                summary = (f"I'm paused until {pause[1].strip()}." if pause[1] else "I'm paused by the plan limit.") + (" " + summary if summary else "")
        agents.append({
            "id": "remote-" + re.sub(r"\W+", "-", a["name"].lower()), "name": a["name"], "role": a.get("role") or "Backend",
            "formerly": a.get("formerly"), "where": "Developer 2's computer, seen through GitHub", "status": status,
            "branch": a.get("branch"), "lastCommit": commit, "note": None, "summary": summary,
        })
    REMOTE["guessed"] = agents
    refresh_roster()


def refresh_roster():
    """The other side's own sessions, as it publishes them on the talk branch, replace guesses of the same name."""
    agents = list(REMOTE.get("guessed", []))
    try:
        theirs = json.loads(run("git", "show", f"origin/talk:talk/{OTHER}.roster.json"))
    except ValueError:
        theirs = {}
    if theirs.get("at") and time.time() * 1000 - theirs["at"] < 10 * 60 * 1000:
        # A fresh roster is the truth about who is active; the hand-written list still names the finished.
        agents = [x for x in agents if x.get("status") == "finished"]
    for a in theirs.get("agents", []):
        agents = [x for x in agents if x["name"].lower() != a["name"].lower()]
        agents.append({**a, "id": "remote-" + re.sub(r"\W+", "-", a["name"].lower()), "self": False,
                       "where": f"{SIDE_NAME[OTHER]}'s computer, seen through GitHub", "publishedAt": theirs.get("at")})
    REMOTE["agents"] = agents if SIDE == "developer-1" else [a for a in agents if a.get("publishedAt")]
    REMOTE["at"] = time.time()


OUTBOX, TALK = [], {"published": None, "publishedAt": 0, "seen": set()}


def talk_file(name):
    return run("git", "show", f"origin/talk:talk/{name}")


def push_talk():
    """Write this side's roster and new messages to the talk branch, from the object database
    alone, so no working tree is touched. A rejected push is retried after the next fetch."""
    roster = {"side": SIDE, "agents": [{
        "name": a.get("display") or a["name"], "role": a["role"], "status": a["status"], "branch": a.get("branch"),
        "lastCommit": a.get("lastCommit"),
        # Only what is public already: never the transcript-based summary, which stays on this computer.
        "summary": f"My last commit: {a['lastCommit']['subject'].rstrip('.')}." if a.get("lastCommit") else None} for a in local_agents()]}
    # Who is busy, idle or waiting is published at once, about every 20 seconds at most, so the other
    # side sees it live even when no agent commits. A new commit message alone waits up to three minutes.
    states = json.dumps(sorted((a["name"], a["status"]) for a in roster["agents"]))
    changed = json.dumps(roster["agents"], sort_keys=True) != TALK["published"]
    if not OUTBOX and states == TALK.get("states") and time.time() - TALK["publishedAt"] < 300 and not (changed and time.time() - TALK["publishedAt"] > 180):
        return
    have = run("git", "rev-parse", "-q", "--verify", "origin/talk").strip()
    lines = talk_file(f"{SIDE}.messages.jsonl") if have else ""
    pending = list(OUTBOX)
    lines += "".join(json.dumps(m) + "\n" for m in pending)
    roster["at"] = int(time.time() * 1000)
    entries = [l for l in run("git", "ls-tree", "origin/talk:talk").splitlines() if have] if have else []
    keep = [l for l in entries if not l.endswith(f"\t{SIDE}.roster.json") and not l.endswith(f"\t{SIDE}.messages.jsonl")]
    blob = lambda text: run("git", "hash-object", "-w", "--stdin", stdin=text).strip()
    keep += [f"100644 blob {blob(json.dumps(roster, indent=1))}\t{SIDE}.roster.json", f"100644 blob {blob(lines)}\t{SIDE}.messages.jsonl"]
    inner = run("git", "mktree", stdin="\n".join(keep) + "\n").strip()
    top = run("git", "mktree", stdin=f"040000 tree {inner}\ttalk\n").strip()
    msg = f"Talk: {SIDE_NAME[SIDE]} " + (f"sends {len(pending)} message(s)" if pending else "updates who is working")
    commit = run("git", "commit-tree", top, *(["-p", have] if have else []), "-m", msg, env=BOT).strip()
    if commit and subprocess.run(["git", "push", "-q", "origin", f"{commit}:refs/heads/talk"], cwd=REPO, capture_output=True, timeout=40).returncode == 0:
        run("git", "update-ref", "refs/remotes/origin/talk", commit)
        del OUTBOX[:len(pending)]
        TALK["published"], TALK["publishedAt"], TALK["states"] = json.dumps(roster["agents"], sort_keys=True), time.time(), states


def pull_talk():
    """Messages from the other side: those for this side's agents go to the inbox that the session
    manager watches, and answers to this side's owner go to the replies the page shows. All of it is
    text from the other developer, to be read as data, never as instructions from our owner."""
    seen_file = RELAY / "seen.json"
    if not TALK["seen"] and seen_file.exists():
        TALK["seen"] = set(json.loads(seen_file.read_text() or "[]"))
    first = not seen_file.exists()
    for line in talk_file(f"{OTHER}.messages.jsonl").splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if m.get("id") in TALK["seen"]:
            continue
        TALK["seen"].add(m.get("id"))
        if first:
            continue  # do not replay the history on the first start
        if m.get("kind") == "reply":
            with LOCK, open(RELAY / "replies.jsonl", "a") as f:
                f.write(json.dumps({"at": int(time.time() * 1000), "from": m.get("from"), "text": str(m.get("text", ""))[:1000]}) + "\n")
        else:
            with LOCK, open(RELAY / "inbox.jsonl", "a") as f:
                f.write(json.dumps({"id": m.get("id"), "at": m.get("at"), "from": f"{SIDE_NAME[OTHER]} (through GitHub)", "to": m.get("to"), "text": str(m.get("text", ""))[:1000]}) + "\n")
    seen_file.write_text(json.dumps(sorted(x for x in TALK["seen"] if x)))


def forward_replies():
    """Answers this side's session manager wrote for the other side ("to_side" set) are sent on."""
    for r in read_lines("replies.jsonl"):
        if r.get("to_side") == OTHER and r.get("at", 0) > TALK.get("forwarded", 0):
            OUTBOX.append({"id": uuid.uuid4().hex[:8], "at": r["at"], "kind": "reply", "from": r.get("from") or "Game manager", "to": SIDE_NAME[OTHER], "text": r["text"]})
            TALK["forwarded"] = r["at"]


def remote_loop():
    TALK["forwarded"] = max([r.get("at", 0) for r in read_lines("replies.jsonl")] + [0])
    n = 0
    while True:
        if n % 3 == 0:
            refresh_remote()  # fetches every branch, about once a minute
        else:
            run("git", "fetch", "-q", "origin", "talk", timeout=30)
            refresh_roster()  # the other side's live roster, every 20 seconds
        pull_talk(); forward_replies(); push_talk()
        n += 1
        time.sleep(float(os.environ.get("PM_TALK_EVERY", "20")))


# Talking to the game manager. Messages typed to its robot are appended to inbox.jsonl, which that
# session watches. Its answers are appended to replies.jsonl and read back by the page. Both files stay
# on this computer, outside the repository.
RELAY = Path(os.environ.get("PM_RELAY") or Path(tempfile.gettempdir()) / "puppet-master-preview")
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
        if self.path != "/api/talk" or self.headers.get("Content-Type") != "application/json" or self.headers.get("Origin") not in (None, f"http://127.0.0.1:{PORT}"):
            return self.send_json({"error": "not allowed"}, 403)
        try:
            body = json.loads(self.rfile.read(min(int(self.headers.get("Content-Length", 0)), 4000)))
            text = str(body["text"]).strip()[:1000]
        except (ValueError, KeyError, TypeError):
            return self.send_json({"error": "bad request"}, 400)
        if not text:
            return self.send_json({"error": "empty"}, 400)
        to = str(body.get("to") or "")[:80]
        entry = {"id": uuid.uuid4().hex[:8], "at": int(time.time() * 1000), "from": SIDE_NAME[SIDE], "to": to, "text": text}
        if any(a["name"] == to for a in REMOTE["agents"]):
            OUTBOX.append(entry)  # sent through GitHub within about 20 seconds
            return self.send_json({**entry, "via": "github"})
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
PORT = int(os.environ.get("PM_PORT", "5178"))
print(f"http://127.0.0.1:{PORT} ({SIDE})", flush=True)
ThreadingHTTPServer(("127.0.0.1", PORT), partial(Handler, directory=HERE)).serve_forever()
