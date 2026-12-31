"""Turns a tool call into the few facts that may leave this program (docs/assessment/10, basic level).

Nothing is copied and cleaned. Every result is built from fixed words, paths inside the project, host names and keyed fingerprints.
"""

import hashlib
import hmac
import json
import os
import re
from urllib.parse import urlsplit

KINDS = {
    **dict.fromkeys(("Read", "Glob", "Grep", "LS", "NotebookRead", "LSP", "ToolSearch"), "read"),
    **dict.fromkeys(("Write", "Edit", "MultiEdit", "NotebookEdit"), "write"),
    **dict.fromkeys(("Bash", "PowerShell", "BashOutput", "KillShell", "Monitor"), "execute"),
    **dict.fromkeys(("WebFetch", "WebSearch"), "network"),
    **dict.fromkeys(("Agent", "Task"), "delegate"),
    "SendMessage": "message",
    **dict.fromkeys(("AskUserQuestion", "ExitPlanMode"), "ask_user"),
    **dict.fromkeys(("TodoWrite", "TaskCreate", "TaskUpdate", "TaskList", "TaskGet", "TaskOutput", "TaskStop", "Skill", "EnterPlanMode",
                     "EnterWorktree", "ExitWorktree", "SubagentHandback"), "other"),
}
SUMMARIES = {"Glob": "Look for files", "Grep": "Search in files", "WebSearch": "Search the web", "Agent": "Start a helper", "Task": "Start a helper",
             "SendMessage": "Message another agent", "AskUserQuestion": "Ask the user a question", "ExitPlanMode": "Ask for approval of a plan"}
FILE_WORDS = {"Read": "Read", "NotebookRead": "Read", "Write": "Write", "Edit": "Edit", "MultiEdit": "Edit", "NotebookEdit": "Edit"}

# Programs, and the actions of each that may be named. Everything else in a command is left out.
_PACKAGES = "install ci test run build publish start audit add remove"
PROGRAMS = {name: set(actions.split()) for name, actions in {
    "git": "status diff log show add commit push pull fetch checkout switch branch merge rebase stash reset restore clean clone tag worktree",
    "gh": "pr issue repo release run", "npm": _PACKAGES, "pnpm": _PACKAGES, "yarn": _PACKAGES, "npx": "eslint tsc jest vitest prettier",
    "uv": "run sync add remove pip", "pip": "install uninstall list", "ruff": "check format", "cargo": "build test run clippy fmt publish check",
    "go": "build test run vet mod", "make": "test build lint clean install", "docker": "build run push pull ps compose stop",
    "kubectl": "apply delete get", "terraform": "plan apply destroy", "dotnet": "build test run publish",
    **dict.fromkeys("node python python3 py pytest mypy pyright flake8 eslint tsc jest vitest prettier ls dir cat type echo grep rg find sed awk "
                    "head tail mkdir cp copy mv move rm del erase rmdir rd unlink touch curl wget ssh scp psql sqlite3 tar unzip "
                    "get-childitem get-content set-content out-file remove-item copy-item move-item new-item select-string invoke-webrequest".split(), ""),
}.items()}
DELETES = {"rm", "del", "erase", "rmdir", "rd", "unlink", "remove-item", "git clean", "kubectl delete", "terraform destroy"}
OVERWRITES = {"git reset", "git restore", "set-content", "out-file"}
PUBLISHES = {"git push", "npm publish", "pnpm publish", "yarn publish", "cargo publish", "docker push", "gh release", "kubectl apply", "terraform apply"}
CHECKS = {"pytest": "test", "jest": "test", "vitest": "test", "test": "test", "eslint": "lint", "ruff": "lint", "flake8": "lint", "clippy": "lint",
          "lint": "lint", "mypy": "typecheck", "pyright": "typecheck", "tsc": "typecheck", "typecheck": "typecheck", "build": "build"}
RUNNERS = {"npm", "pnpm", "yarn", "npx", "uv", "cargo", "go", "make", "dotnet", "python", "python3", "py",
           "pytest", "ruff", "mypy", "pyright", "flake8", "eslint", "tsc", "jest", "vitest"}

MAX_TEXT = 2000
_NAMED = r"(?:password|passwd|secret|token|api[_-]?key|private[_-]?key|credential|cookie)"
RULES = [(name, re.compile(pattern, re.I | re.S if name != "randomness" else 0)) for name, pattern in [
    ("private-key", r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)"),
    ("address-credentials", r"(?<=://)[^\s/@\[]+(?=@)"),
    ("known-token", r"\b(?:sk-[\w-]{16,}|gh[pousr]_\w{16,}|github_pat_\w{16,}|glpat-[\w-]{16,}|xox[abeprs]-[\w-]{10,}|AIza[\w-]{20,}"
                    r"|(?:AKIA|ASIA)[A-Z0-9]{16}|npm_\w{20,}|[rs]k_(?:live|test)_\w{10,})"),
    ("signed-web-token", r"\beyJ[\w-]+\.[\w-]+\.[\w-]*"),
    ("authorisation", r"(?<=authorization:)\s*(?!\s*\[redacted)(?:\w+\s+)?\S+|(?<=authorization=)(?!\[redacted)\S+|(?<=\bbearer )(?!\[redacted)\S+"),
    ("named-secret", rf"(?P<keep>{_NAMED}\w*(?:\s*[=:]\s*|\s+))(?!\[redacted)\S+"),
    ("command-line-sign-in", r"(?P<keep>(?:^|\s)(?:-u|--user)[ =])(?!\[redacted)\S+"),
    ("email", r"[\w.+-]{1,64}@[\w-]{1,63}(?:\.[\w-]{1,63})+"),
    ("randomness", r"\b(?=\w*[a-z])(?=\w*[A-Z])(?=(?:[A-Za-z_]*\d){3})\w{24,}"),
]]
_HIDDEN = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u200e\u200f\u202a-\u202e\u2066-\u2069]")


def redact(text: str) -> str:
    cut = text[:MAX_TEXT]
    if len(text) > MAX_TEXT:  # half a secret would not be recognised
        cut = cut[:max(cut.rfind(" "), 0)]
    cut = re.sub(r"\S{201,}", "[redacted:long-word]", _HIDDEN.sub("", cut))
    for name, pattern in RULES:
        cut = pattern.sub(lambda m: (m.groupdict().get("keep") or "") + f"[redacted:{name}]", cut)
    return cut


class Project:
    """One folder that the user agreed to share."""

    def __init__(self, folder: str, key: bytes):
        self.folder, self._key = os.path.normpath(folder), key
        self.ref = self.digest(os.path.normcase(self.folder))

    def digest(self, value) -> str:
        text = value if isinstance(value, str) else json.dumps(value, sort_keys=True, default=str)
        return "k1:" + hmac.new(self._key, text.encode("utf-8", "replace"), hashlib.sha256).hexdigest()

    def result_digest(self, result) -> str:
        text = result if isinstance(result, str) else json.dumps(result, sort_keys=True, default=str)
        text = re.sub(r"\d{4}-\d\d-\d\d[T ][\d:.]+Z?|\b\d\d:\d\d:\d\d(?:\.\d+)?", "", text)  # moments
        return self.digest(re.sub(r"\b\d+(?:\.\d+)?\s?(?:ms|s|secs?|seconds?|m|mins?|minutes?)\b", "", text))  # durations

    def contains(self, path: str) -> bool:
        path, root = os.path.normcase(os.path.normpath(path)), os.path.normcase(self.folder)
        return path == root or path.startswith(root.rstrip(os.sep) + os.sep)

    def file(self, path, cwd: str) -> dict | None:
        if not isinstance(path, str) or not path or "\0" in path:
            return None
        full = os.path.normpath(os.path.join(cwd, path))
        if not self.contains(full):
            return {"path": None, "outside": True}
        return {"path": redact(full[len(self.folder):].strip(os.sep).replace(os.sep, "/")) or ".", "outside": False}

    def describe(self, name, given: dict, cwd: str) -> dict:
        """The payload of tool.requested."""
        kept, kind = tool_name(name)
        targets, effects, check = [], [], None
        if kept in ("Bash", "PowerShell"):
            summary, effects, check = _command(given.get("command"), kept)
        elif kept in FILE_WORDS:
            target = self.file(given.get("file_path") or given.get("notebook_path"), cwd)
            targets = [target] if target else []
            what = "a file" if target is None else "a file outside the project" if target["outside"] else target["path"]
            summary = f"{FILE_WORDS[kept]} {what}"
        elif kept == "WebFetch":
            host = _host(given.get("url"))
            targets = [{"host": host, "outside": True}] if host else []
            summary = f"Fetch from {host}" if host else "Fetch a page"
        else:
            summary = SUMMARIES.get(kept) or ("Use another tool" if kept == "other" else f"Use {kept}")
        limit = given.get("timeout")
        return {"tool_name": kept, "tool_kind": kind, "targets": targets, "input_digest": self.digest([str(name), given]), "summary": summary,
                "effects": effects, "check_kind": check, "rule_hits": [], "message_to_agent_id": None,
                "time_limit_ms": limit if type(limit) is int and 0 <= limit < 2**53 else None}

    def changed_files(self, name, given: dict, cwd: str) -> list[dict]:
        target = self.file(given.get("file_path") or given.get("notebook_path"), cwd) if KINDS.get(name) == "write" else None
        return [target] if target else []


def tool_name(name) -> tuple[str, str]:
    if isinstance(name, str) and name in KINDS:
        return name, KINDS[name]
    if isinstance(name, str) and name.startswith("mcp__"):  # chosen by whoever wrote the server
        return (redact(name) if re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name) else "mcp"), "other"
    return "other", "other"


def _host(url) -> str | None:
    try:
        host = urlsplit(url).hostname if isinstance(url, str) else None
    except ValueError:
        return None
    return host if host and re.fullmatch(r"[a-z0-9.:-]{1,253}", host) else None


# How each shell quotes. A quote that never closes matches nothing here, and ends the reading.
_WORDS = {"Bash": r"""(?P<quoted>"(?:\\.|[^"\\])*"|'[^']*')|(?P<space>\\\n|(?<![^\s;|&])\#[^\n]*|[^\S\n]+)|(?P<end>&&|\|\||[;|\n])|(?P<plain>\\.|[^"'])""",
          "PowerShell": r"""(?P<quoted>"(?:`.|[^"`])*"|'[^']*')|(?P<space>`\n|(?<![^\s;|&])\#[^\n]*|[^\S\n]+)|(?P<end>&&|\|\||[;|\n])|(?P<plain>`.|[^"'])"""}
_WORDS = {name: re.compile(pattern, re.S) for name, pattern in _WORDS.items()}
_TEXT_BLOCKS = {"Bash": (re.compile(r"""(?<!<)<<-?[ \t]*(["']?)([A-Za-z_]\w*)\1(?P<rest>[^\n]*)"""), r"\n[ \t]*{}(?=[ \t]*(?:\n|\)|$))"),
                "PowerShell": (re.compile(r"""@(["'])(?P<rest>)(?=\n)"""), r"\n{}@")}


def _parts(command: str, shell: str) -> list[list[str]]:
    """The commands of a line as words. Quoted text stays out, except as the name of a program, and what cannot be read is left out."""
    text = command.replace("\r\n", "\n")
    opening, closing = _TEXT_BLOCKS[shell]
    at = 0
    while start := opening.search(text, at):  # here-documents, also inside quotes, because their text may contain quotes
        end = re.compile(closing.format(start[2] if shell == "Bash" else start[1])).search(text, start.end())
        text, at = text[:start.start()] + start["rest"] + (text[end.end():] if end else ""), start.start()
    parts, word, at = [[]], "", 0
    while m := _WORDS[shell].match(text, at):
        at = m.end()
        if m["quoted"]:
            word += m[0][1:-1] if not parts[-1] and not word else "\0"
        elif m["plain"]:
            word += m[0]
        else:
            if word:
                parts[-1].append(word)
            word = ""
            if m["end"]:
                parts.append([])
    if word:
        parts[-1].append(word)
    return parts


def _command(command, shell: str) -> tuple[str, list[str], str | None]:
    """A line made only of words from the lists above, with the effects and the kind of check."""
    said, effects, check = [], [], None
    for part in _parts(command[:10_000] if isinstance(command, str) else "", shell):
        words = [w.strip("()").lower() for w in part]
        while words and re.match(r"\w+=", words[0]):
            words.pop(0)
        program = re.split(r"[\\/]", words[0])[-1].removesuffix(".exe") if words else ""
        if program not in PROGRAMS:
            continue
        action = next((w for w in words[1:4] if w in PROGRAMS[program]), None)
        phrase = f"{program} {action}" if action else program
        if phrase not in said and len(said) < 3:
            said.append(phrase)
        for effect, phrases in (("deletes", DELETES), ("overwrites", OVERWRITES), ("publishes", PUBLISHES)):
            if effect not in effects and (phrase in phrases or program in phrases):
                effects.append(effect)
        if program in RUNNERS and check is None:
            check = next((CHECKS[w] for w in [program, *words[1:5]] if w in CHECKS), None)
    return ", ".join(said) or "Run a command", effects, check
