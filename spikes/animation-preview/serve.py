"""SPIKE. Local-only server for the preview. Usage: python3 serve.py

/api/agents lists the real sessions working on this project:
- Claude Code sessions on this computer, from `claude agents --json`, limited to this
  repository and its worktrees. Nothing else about them is read.
- Developer 2's sessions on the other computer, which cannot be seen directly. They are
  named in docs/plan/backend/agents.json and followed through their branches on GitHub.

Talking across the two computers goes through the shared branch "talk" on GitHub, because both
developers can already push there and nothing has to be put on the public internet. Each side
writes only its own two files, so the two never conflict:
  talk/<side>.roster.sealed    who is working on this side, and what each session is doing now
  talk/<side>.messages.sealed  messages from this side to the other side's agents, and replies
Both are sealed with the room key, which the friends share privately and never through the
repository, because the repository is public. Without the key nothing is published.
Run it as `PM_SIDE=developer-2 python3 serve.py` on Developer 2's computer.
"""
import base64, hashlib, hmac, json, os, re, secrets, subprocess, tempfile, threading, time, uuid
from functools import partial
from glob import glob
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
activity = runpy.run_path(str(HERE.parent / "presence" / "hook.py"))["activity"]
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


PAUSED = re.compile(r"paused until ([^.]+)|(usage|plan) limit", re.I)
WAITING = re.compile(r"until you|waiting (?:for|on) (?:you|your)|need(?:s)? (?:you|your)|your (?:answer|approval|call|decision)|type exactly|do you want|should I|would you like|which (?:one|option)", re.I)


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


def last_words(cwd, session_id, phrases=None):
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
    words = None
    for line in reversed(lines):
        try:
            d = json.loads(line)
        except ValueError:
            continue
        content = (d.get("message") or {}).get("content") if isinstance(d.get("message"), dict) else None
        if d.get("type") == "assistant" and isinstance(content, list):
            blocks = [x for x in content if isinstance(x, dict)]
            if phrases is not None:
                for block in reversed(blocks):
                    tool, args = block.get("name"), block.get("input", {})
                    if block.get("type") != "tool_use" or not isinstance(tool, str) or not tool or not isinstance(args, dict):
                        continue
                    try:
                        phrase = activity(tool, {"tool_input": args}, cwd)
                    except (ValueError, RuntimeError, OSError):
                        continue
                    if phrase not in phrases:
                        phrases.append(phrase)
                    if len(phrases) == 6:
                        phrases = None
                        break
            if not words:
                text = " ".join(x.get("text", "") for x in blocks if x.get("type") == "text").strip()
                if text:
                    words = plain(text), bool(WAITING.search(plain(text, 3, 600) + " " + text[-600:]) or text.endswith("?"))
            if words and phrases is None:
                return words
    return words or (None, False)


# The room key: PM_ROOM_KEY, or the file ~/.puppet-master/room-key. Friends in one room share it privately.
KEY_FILE = Path.home() / ".puppet-master" / "room-key"
_KEYS = {}


def room_keys():
    phrase = os.environ.get("PM_ROOM_KEY") or (KEY_FILE.read_text().strip() if KEY_FILE.exists() else "")
    if not phrase:
        return None
    if phrase not in _KEYS:
        master = hashlib.pbkdf2_hmac("sha256", phrase.encode(), b"puppet-master-room-v1", 200_000)
        _KEYS[phrase] = (hmac.new(master, b"encrypt", "sha256").digest(), hmac.new(master, b"authenticate", "sha256").digest())
    return _KEYS[phrase]


def _stream(key, nonce, n):
    out, i = b"", 0
    while len(out) < n:
        out += hmac.new(key, nonce + i.to_bytes(8, "big"), "sha256").digest()
        i += 1
    return out[:n]


def seal(text):
    """Encrypt then authenticate, with HMAC-SHA256 as both the key stream and the tag. Standard
    library only, so it runs on both developers' computers without installing anything."""
    enc, mac = room_keys()
    nonce, data = secrets.token_bytes(16), text.encode()
    body = bytes(a ^ b for a, b in zip(data, _stream(enc, nonce, len(data))))
    tag = hmac.new(mac, nonce + body, "sha256").digest()
    return json.dumps({"v": 1, "n": base64.b64encode(nonce).decode(), "c": base64.b64encode(body).decode(), "t": base64.b64encode(tag).decode()})


def unseal(blob):
    keys = room_keys()
    if not keys or not blob.strip():
        return ""
    try:
        d = json.loads(blob)
        nonce, body, tag = (base64.b64decode(d[k]) for k in ("n", "c", "t"))
    except (ValueError, KeyError, TypeError):
        return ""
    if not hmac.compare_digest(tag, hmac.new(keys[1], nonce + body, "sha256").digest()):
        return ""  # a different room, or tampered with
    return bytes(a ^ b for a, b in zip(body, _stream(keys[0], nonce, len(body)))).decode("utf-8", "ignore")


PRESENCE = Path.home() / ".puppet-master" / "presence"


def presence(session_id):
    """What spikes/presence/hook.py last recorded for a session, if the hook is installed."""
    try:
        return json.loads((PRESENCE / f"{re.sub(r'[^A-Za-z0-9-]', '', session_id)}.json").read_text())
    except (OSError, ValueError):
        return None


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
        sid = a.get("sessionId", "")
        if not re.fullmatch(r"[A-Za-z0-9-]{1,64}", sid or ""):
            continue
        live = presence(sid)
        phrases = []
        said, asks = last_words(cwd, sid, None if live else phrases)
        status = a.get("status", "unknown")
        if status == "idle" and asks:
            status = "waiting"
        doing, recent = None, []
        if live:
            if live.get("state") == "waiting" or (live.get("state") == "working" and status != "busy" and time.time() * 1000 - live.get("at", 0) < 120_000):
                status = live["state"]
            doing = live.get("doing") if status in ("busy", "working", "waiting") or live.get("doing") in ("done with the turn", "just starting") else None
            recent = [x["doing"] for x in live.get("timeline", [])[-6:-1]][::-1]
        else:
            if status == "busy" and phrases:
                doing = phrases.pop(0)
            recent = phrases[:5]
        out.append({
            **({} if live else {"activitySource": "transcript"}),
            "summary": " ".join(x for x in [f"Right now I'm {doing}." if doing else None, said] if x),
            "doing": doing, "recent": recent,
            "id": f"local-{sid}", "name": a.get("name") or "Claude Code", "where": "This computer, live",
            "permission": bool(live and live.get("doing") == "waiting for permission"),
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
        status = "finished" if a.get("status") == "finished" else "working" if fresh else "unknown"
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
            "branch": a.get("branch"), "lastCommit": commit, "note": None,
            "summary": (f"I can't be seen right now: my side last showed activity {round((time.time() * 1000 - commit['at']) / 60000)} minutes ago, so I may still be working. " if status == "unknown" and commit else "") + (summary or ""),
        })
    REMOTE["guessed"] = agents
    refresh_roster()


def refresh_roster():
    """The other side's own sessions, as it publishes them on the talk branch, replace guesses of the same name."""
    agents = list(REMOTE.get("guessed", []))
    try:
        theirs = json.loads(unseal(talk_file(f"{OTHER}.roster.sealed")) or "{}")
    except ValueError:
        theirs = {}
    live = theirs.get("at") and time.time() * 1000 - theirs["at"] < 10 * 60 * 1000
    if live:
        # A fresh roster is the truth about who is active; the hand-written list still names the finished.
        agents = [x for x in agents if x.get("status") == "finished"]
    for a in theirs.get("agents", []):
        if not live:
            a = {**a, "doing": None, "recent": [], "status": "unknown"}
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
    agents = local_agents()
    for agent in agents:
        if agent.get("activitySource") == "transcript":
            agent.pop("doing", None)
            agent.pop("recent", None)
    roster = {"side": SIDE, "agents": [{
        "name": a.get("display") or a["name"], "role": a["role"], "permission": a.get("permission"), "status": a["status"], "branch": a.get("branch"),
        "lastCommit": a.get("lastCommit"), **{k: a[k] for k in ("doing", "recent") if k in a},
        # Never the transcript-based summary, which stays on this computer; only the hook's safe words.
        "summary": " ".join(x for x in [
            f"Right now I'm {a['doing']}." if a.get("doing") else None,
            f"Before that: {', '.join(a['recent'][:3])}." if a.get("recent") else None,
            f"My last commit: {a['lastCommit']['subject'].rstrip('.')}." if a.get("lastCommit") else None] if x) or None} for a in agents]}
    # Who is busy, idle or waiting is published at once, about every 20 seconds at most, so the other
    # side sees it live even when no agent commits. A new commit message alone waits up to three minutes.
    if not room_keys():
        return  # nothing goes to the public repository unsealed
    states = json.dumps(sorted((a["name"], a["status"], a.get("doing") or "") for a in roster["agents"]))
    changed = json.dumps(roster["agents"], sort_keys=True) != TALK["published"]
    if not OUTBOX and states == TALK.get("states") and time.time() - TALK["publishedAt"] < 300 and not (changed and time.time() - TALK["publishedAt"] > 180):
        return
    have = run("git", "rev-parse", "-q", "--verify", "origin/talk").strip()
    lines = unseal(talk_file(f"{SIDE}.messages.sealed")) if have else ""
    pending = list(OUTBOX)
    lines += "".join(json.dumps(m) + "\n" for m in pending)
    roster["at"] = int(time.time() * 1000)
    entries = [l for l in run("git", "ls-tree", "origin/talk:talk").splitlines() if have] if have else []
    mine = tuple(f"\t{SIDE}.{x}" for x in ("roster.json", "messages.jsonl", "roster.sealed", "messages.sealed"))
    keep = [l for l in entries if not l.endswith(mine)]  # the old unsealed files go too
    blob = lambda text: run("git", "hash-object", "-w", "--stdin", stdin=text).strip()
    keep += [f"100644 blob {blob(seal(json.dumps(roster)))}\t{SIDE}.roster.sealed", f"100644 blob {blob(seal(lines))}\t{SIDE}.messages.sealed"]
    inner = run("git", "mktree", stdin="\n".join(keep) + "\n").strip()
    top = run("git", "mktree", stdin=f"040000 tree {inner}\ttalk\n").strip()
    msg = f"Talk: {SIDE_NAME[SIDE]} " + (f"sends {len(pending)} message(s)" if pending else "updates who is working")
    commit = run("git", "commit-tree", top, *(["-p", have] if have else []), "-m", msg, env=BOT).strip()
    if commit and subprocess.run(["git", "push", "-q", "origin", f"{commit}:refs/heads/talk"], cwd=REPO, capture_output=True, timeout=40).returncode == 0:
        run("git", "update-ref", "refs/remotes/origin/talk", commit)
        for event in pending:
            append("published.jsonl", {"id": event["id"]})
        del OUTBOX[:len(pending)]
        TALK["published"], TALK["publishedAt"], TALK["states"] = json.dumps(roster["agents"], sort_keys=True), time.time(), states


def append(name, entry):
    with LOCK, (RELAY / name).open("a") as f:
        f.write(json.dumps(entry) + "\n")


def queue(agent, entry):
    entry.update(agent=agent["id"], to=agent.get("display") or agent["name"])
    append("mailbox/" + agent["id"] + ".jsonl", entry)


def messages():
    answered = {r.get("id") for r in read_lines("replies.jsonl") if r.get("id")}
    delivered = {r["id"] for r in read_lines("receipts.jsonl")}
    published = {r["id"] for r in read_lines("published.jsonl")}
    rows = read_lines("sent.jsonl")
    for box in (RELAY / "mailbox").glob("local-*.jsonl"):
        marks = box.with_suffix(".delivered")
        if marks.exists():
            delivered.update(marks.read_text().splitlines())
        rows.extend(read_lines(box))
    for m in rows:
        m["state"] = ("Answered" if m["id"] in answered else "Delivered" if m["id"] in delivered
                      else "Sent" if m["id"] in published else "Waiting to send" if m["agent"].startswith("remote-") else "Queued")
    return sorted(rows, key=lambda m: m["at"])


def pull_talk():
    seen_file = RELAY / "seen.json"
    seen = TALK["seen"]
    if not seen and seen_file.exists():
        seen.update(json.loads(seen_file.read_text()))
    now = int(time.time()*1000)
    recent = [r for r in read_lines("accepted.jsonl") if now-r["at"] < 60000 and r["side"] == OTHER]
    agents = None
    sent = {m["id"]: m for m in read_lines("sent.jsonl")}
    for line in unseal(talk_file(f"{OTHER}.messages.sealed")).splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if not isinstance(m, dict) or not isinstance(m.get("id"), str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", m["id"]):
            continue
        event = m["id"]
        if event in seen:
            continue
        seen.add(event)
        if not seen_file.exists() and now - m.get("at", 0) > 86400000:
            continue
        if m.get("kind") in ("reply", "delivered"):
            mid = m.get("request", event)
            if "request" in m and (not isinstance(mid, str) or mid not in sent):
                continue
            if m.get("kind") == "delivered":
                if mid in sent:
                    append("receipts.jsonl", {"id": mid})
            else:
                append("replies.jsonl", {"id": mid, "at": now, "from": m.get("from"),
                       "agent": sent.get(mid, {}).get("agent"), "text": str(m.get("text", ""))[:1000]})
            continue
        if len(event) > 80 or os.getenv("PM_ACCEPT_FROM_FRIENDS") == "0":
            continue
        if len(recent) >= 10:
            append("replies.jsonl", {"at": now, "id": event, "from": "Office", "to_side": OTHER,
                   "text": "Too many messages; try again in a minute."})
            continue
        if agents is None:
            agents = local_agents()
        agent = next((a for a in agents if m.get("to") in (a["name"], a.get("display") or a["name"])), None)
        if agent:
            recent.append({"at": now, "side": OTHER})
            append("accepted.jsonl", recent[-1])
            queue(agent, {"id": event, "at": now, "from": SIDE_NAME[OTHER], "from_side": OTHER,
                          "text": str(m.get("text", ""))[:500]})
        else:
            seen.discard(event)  # roster may be temporarily unavailable
    seen_file.write_text(json.dumps(sorted(seen)))


def forward_replies():
    # Rebuild unsent events after a restart. Only a successful push acknowledges them.
    known = {e["id"] for e in read_lines("published.jsonl")} | {e["id"] for e in OUTBOX}
    def stage(event):
        if event["id"] not in known:
            OUTBOX.append(event)
            known.add(event["id"])
    for m in messages():
        if m["agent"].startswith("remote-"):
            stage({k: m[k] for k in ("id", "at", "from", "to", "text")})
        elif m.get("from_side") == OTHER and m["state"] != "Queued":
            stage({"id": "d-" + m["id"], "request": m["id"], "kind": "delivered", "at": int(time.time()*1000)})
    for r in read_lines("replies.jsonl"):
        if r.get("to_side") == OTHER:
            mid = r.get("id", str(r["at"]))
            stage({"id": f"r-{mid}-{r['at']}", "request": mid, "kind": "reply", "at": r["at"],
                   "from": r.get("from") or "Game manager", "to": SIDE_NAME[OTHER], "text": r["text"]})


def remote_loop():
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


RELAY = Path(os.environ.get("PM_RELAY") or Path.home() / ".puppet-master" / "relay")
(RELAY / "mailbox").mkdir(parents=True, exist_ok=True)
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
        target = body.get("agent")
        agents = REMOTE["agents"] + ([] if str(target).startswith("remote-") else local_agents())
        agent = next((a for a in agents if (a["id"] == target if target else a["name"] == body.get("to"))), None)
        if not agent or agent.get("status") in ("ended", "finished"):
            return self.send_json({"error": "unknown agent"}, 404)
        if body.get("feedback"):
            text = f"Corrective feedback from {SIDE_NAME[SIDE]}: {text}"
        entry = {"id": uuid.uuid4().hex, "at": int(time.time()*1000), "from": SIDE_NAME[SIDE],
                 "agent": agent["id"], "to": agent["name"], "text": text[:500]}
        if agent["id"].startswith("remote-"):
            append("sent.jsonl", entry)
            return self.send_json({**entry, "via": "github"})
        queue(agent, entry)
        self.send_json(entry)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/messages":
            return self.send_json({"messages": messages()})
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


PORT = int(os.environ.get("PM_PORT", "5178"))

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), partial(Handler, directory=HERE))
    if os.getenv("PM_OFFLINE") != "1":
        threading.Thread(target=remote_loop, daemon=True).start()
    print(f"http://127.0.0.1:{PORT} ({SIDE})", flush=True)
    server.serve_forever()
