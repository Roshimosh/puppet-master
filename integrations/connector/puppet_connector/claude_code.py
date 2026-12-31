"""Turns the hooks of Claude Code into events (the table in section 6 of docs/assessment/05). The answers to the hooks come from desk.py.

Only named fields are read. Everything here runs on one thread, after the agent has been answered.
"""

import re
import uuid
from dataclasses import dataclass, field

from .describe import Project
from .store import Store

CHECK_EVERY = 60  # seconds without anything from an open session
CLEAR_WITHIN = 60  # a session that starts by /clear follows the one it replaces closely
REPORTS = {"approvals": True, "usage": False, "helpers": True, "checks": True, "steps": False, "wake": False}
START_KINDS = {"startup": "new", "resume": "resumed", "clear": "cleared", "fork": "forked"}
END_REASONS = {"clear": "replaced", "resume": "replaced", "logout": "logout", "prompt_input_exit": "user_exit"}
HELPERS = {"general-purpose", "Explore", "Plan", "claude", "claude-code-guide", "statusline-setup", "web-fetch"}
FAILURES = {"rate_limit": "rate_limit", "authentication_failed": "authentication", "oauth_org_not_allowed": "authentication",
            "cloud_credential_error": "authentication", "account_on_hold": "billing", "billing_error": "billing", "server_error": "server",
            "max_output_tokens": "output_limit", "invalid_request": "request", "model_not_found": "request"}
INTERRUPTERS = {"user": "user", "session": "another_agent", "system": "system"}
ANSWERS = {"accept": "answered", "decline": "denied", "cancel": "cancelled"}
QUESTIONS = {"AskUserQuestion": "question", "ExitPlanMode": "plan_approval"}


@dataclass
class Call:
    fingerprint: str
    helper: str | None
    asked: bool = False  # the user was asked about it


@dataclass
class Session:
    agent_id: str
    project: Project
    seen: float
    sequence: int = 0  # of its newest event
    started: str | None = None  # the source of the start, until something else happens
    prompt: str | None = None
    turn: bool = False
    calls: dict[str, Call] = field(default_factory=dict)
    done: set[str] = field(default_factory=set)  # calls of this turn that are over
    helpers: set[str] = field(default_factory=set)
    background: set[str] = field(default_factory=set)  # helpers that outlive the turn
    loose: list[tuple[str, str | None]] = field(default_factory=list)  # requests that could not be matched to one call
    forms: list[str] = field(default_factory=list)


def known(value, table: dict, otherwise=None):
    return table.get(value, otherwise) if isinstance(value, str) else otherwise


def identifier(value) -> str | None:
    return value if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.:-]{1,200}", value) else None


def number(value) -> int | None:
    return int(value) if type(value) in (int, float) and 0 <= value < 2**53 else None


class ClaudeCode:
    def __init__(self, store: Store, key: bytes):
        self.store = store
        self.on_over = lambda session_id, whole, at: None  # told when a check shows that a turn or a whole session is over
        self.projects = {folder: (Project(folder, key), label) for folder, label in store.projects()}
        folders = {agent_id: folder for agent_id, folder, _ in store.agents()}
        # Sessions that were open when the connector stopped. They are checked at once.
        self.open = {s: Session(a, self.projects[folders[a]][0], 0) for s, (a, is_open, _, _) in store.sessions().items() if is_open}

    def restarted(self, at: float) -> None:
        """We cannot know what happened while we were not running."""
        if self.store.last:
            self.store.add("events.lost", {"reason": "connector_restarted", "first_lost_sequence": None, "lost_count": None}, at)

    def register(self, agent_id: str, folder: str, name: str, at: float) -> None:
        self.store.add("agent.registered", {"name": name, "project_ref": self.projects[folder][0].ref, "reports": REPORTS}, at, agent_id=agent_id)

    def register_all(self, at: float) -> None:
        for agent in self.store.agents():
            if not self.store.disconnected(agent[0]):
                self.register(*agent, at)

    def handle(self, hook, at: float, counts: bool = True) -> None:
        """A hook does not count when our answer took away its meaning, as for a Stop after which the turn goes on."""
        if not isinstance(hook, dict):
            return
        name, session_id = hook.get("hook_event_name"), identifier(hook.get("session_id"))
        handler = self._handlers.get(name) if isinstance(name, str) else None
        if handler is None or session_id is None:
            return
        cwd = hook.get("cwd") if isinstance(hook.get("cwd"), str) else ""
        source = hook.get("source") if name == "SessionStart" else None
        s = self.open.get(session_id)
        if s and source is not None and s.started == source:
            return  # the same hook from a second settings file
        if s is None or source in ("startup", "resume", "clear", "fork"):
            s = self._attach(session_id, source, cwd, at)
            if s is None:
                return  # not a folder that the user shared
        s.seen = at
        helper = identifier(hook.get("agent_id"))

        def send(kind, payload, call=None, evidence="observed"):
            s.sequence = self.store.add(kind, payload, at, agent_id=s.agent_id, evidence=evidence, mechanism="hook", name=name, session_id=session_id,
                                        turn_id=identifier(hook.get("prompt_id")), subagent_id=helper, tool_call_id=call)

        given = hook.get("tool_input") if isinstance(hook.get("tool_input"), dict) else {}
        if counts:
            handler(self, s, hook, send, helper, identifier(hook.get("tool_use_id")), given, cwd or s.project.folder)
        s.started = source
        if name == "SessionEnd":
            self.open.pop(session_id, None)
            reason = hook.get("reason")
            self.store.set_session(session_id, s.agent_id, False, at, "clear" if reason == "clear" else "ended")

    # Which agent a session belongs to

    def _attach(self, session_id: str, source, cwd: str, at: float) -> Session | None:
        sessions = self.store.sessions()
        busy = {a for s, (a, is_open, _, _) in sessions.items() if is_open and s != session_id}
        agents = self.store.agents()
        agent = None
        if session_id in sessions and sessions[session_id][0] not in busy:
            agent = next(a for a in agents if a[0] == sessions[session_id][0])
        else:
            folder = next((f for f in sorted(self.projects, key=len, reverse=True) if cwd and self.projects[f][0].contains(cwd)), None)
            if folder is None:
                return None
            free = [a for a in agents if a[1] == folder and a[0] not in busy]
            if source == "clear":
                cleared = [a for a, _, reason, ended in sessions.values() if reason == "clear" and at - ended <= CLEAR_WITHIN]
                agent = next((a for i in reversed(cleared) for a in free if a[0] == i), None)
            if agent is None and source != "fork" and free:
                agent = free[0]
            if agent is None:
                taken = sum(a[1] == folder for a in agents)
                name = self.projects[folder][1] + (f" {taken + 1}" if taken else "")
                agent = (self.store.add_agent(folder, name), folder, name)
                self.register(*agent, at)
        if self.store.disconnected(agent[0]):
            return None  # nor does a new session take its place, because the user did not ask for that
        self.store.set_session(session_id, agent[0], True, at)
        self.open[session_id] = Session(agent[0], self.projects[agent[1]][0], at)
        return self.open[session_id]

    # What we did ourselves

    def refused(self, session_id: str, call: str | None, helper: str | None, at: float, ends_turn: bool = False) -> None:
        s = self.open.get(session_id)
        if s is None:
            return

        def send(kind, payload, call=None):
            s.sequence = self.store.add(kind, payload, at, agent_id=s.agent_id, name="command", session_id=session_id, turn_id=s.prompt,
                                        subagent_id=helper, tool_call_id=call)

        if self._over(s, call):
            send("tool.refused", {"refused_by": "puppet_master"}, call)
        if ends_turn:
            self._end_turn(s, send, "cancelled")  # no hook of Claude Code reports it

    def task_started(self, session_id: str, task_id: str, at: float) -> None:
        """Claude Code sees one long turn. A task gets one of its own, so that its end can be told."""
        if s := self.open.get(session_id):
            s.turn = True
            s.sequence = self.store.add("turn.started", {"trigger": "unknown"}, at, agent_id=s.agent_id, evidence="inferred", name="command",
                                        session_id=session_id, turn_id=s.prompt, task_id=task_id)

    def disconnect(self, agent_id: str, at: float) -> None:
        self.store.disconnect(agent_id)
        for session_id in [i for i, s in self.open.items() if s.agent_id == agent_id]:
            self.open.pop(session_id)
            self.store.set_session(session_id, agent_id, False, at, "disconnected")

    # One method for each hook

    def _session_start(self, s, hook, send, helper, call, given, cwd):
        source, model = hook.get("source"), hook.get("model")
        if source == "compact":
            # The hook does not say who asked. The user can only do it between turns.
            return send("context.compacted", {"trigger": "automatic" if s.turn else "manual"}, evidence="inferred")
        replaced = None
        if source == "clear":
            replaced = next((i for i, (a, _, reason, _) in reversed(self.store.sessions().items()) if a == s.agent_id and reason == "clear"), None)
        send("session.started", {"start_kind": known(source, START_KINDS, "new"), "title": None, "previous_session_id": replaced,
                                 "model": model if isinstance(model, str) and re.fullmatch(r"claude-[a-z0-9.\[\]-]{1,60}", model) else None})

    def _prompt(self, s, hook, send, helper, call, given, cwd):
        prompt = identifier(hook.get("prompt_id"))
        if prompt is None or prompt != s.prompt:
            s.prompt, s.turn, s.done, s.calls, s.loose, s.forms = prompt, True, set(), {}, [], []
            send("turn.started", {"trigger": "prompt"})

    def _tool_asked(self, s, hook, send, helper, call, given, cwd):
        if call in s.calls or call in s.done:
            return
        s.turn = s.turn or helper is None
        payload = s.project.describe(hook.get("tool_name"), given, cwd)
        send("tool.requested", payload, call)
        if call:
            s.calls[call] = Call(payload["input_digest"], helper)
        if kind := known(hook.get("tool_name"), QUESTIONS):
            self._ask(s, send, kind, payload["summary"], call, helper)

    def _ask(self, s, send, kind, summary, call, helper):
        request = str(uuid.uuid4())
        if call:
            s.calls[call].asked = True
        else:
            s.loose.append((request, helper))
        send("approval.requested", {"request_id": request, "kind": kind, "summary": summary}, call)

    def _permission(self, s, hook, send, helper, call, given, cwd):
        payload = s.project.describe(hook.get("tool_name"), given, cwd)
        same = [i for i, c in s.calls.items() if (c.fingerprint, c.helper) == (payload["input_digest"], helper)]
        if same and all(s.calls[i].asked for i in same):
            return  # a question tool has said so already
        self._ask(s, send, "permission", payload["summary"], same[0] if len(same) == 1 else None, helper)

    def _over(self, s, call) -> bool:
        """Marks a call as over. False when it already was."""
        if call in s.done:
            return False
        s.calls.pop(call, None)
        if call:
            s.done.add(call)
        return True

    def _tool_done(self, s, hook, send, helper, call, given, cwd):
        if not self._over(s, call):
            return
        result = hook.get("tool_response")
        about = result if isinstance(result, dict) else {}
        if given.get("run_in_background") is True or about.get("backgroundTaskId") or about.get("status") == "async_launched":
            if started := identifier(about.get("agentId")):
                s.background.add(started)
            return send("tool.closed", {"outcome": "detached"}, call)
        send("tool.succeeded", {"exit_code": None, "result_digest": None if result is None else s.project.result_digest(result),
                                "changed_files": s.project.changed_files(hook.get("tool_name"), given, cwd), "duration_ms": number(hook.get("duration_ms"))}, call)

    def _tool_failed(self, s, hook, send, helper, call, given, cwd):
        if not self._over(s, call):
            return
        if hook.get("is_interrupt") is True:
            return send("tool.closed", {"outcome": "cancelled"}, call)
        error = hook.get("error") if isinstance(hook.get("error"), str) else ""
        code = re.match(r"Exit code (\d{1,10})\b", error)
        start = error[:500].lower()
        kind = ("exit_code" if code else "time_limit" if "timed out" in start else "not_found" if re.search(r"not found|does not exist|enoent|no such file", start)
                else "access" if re.search(r"permission denied|access is denied|eacces|eperm", start) else "other")
        send("tool.failed", {"exit_code": int(code[1]) if code else None, "error_kind": kind, "error_line": None,
                             "result_digest": s.project.result_digest(error) if error else None, "duration_ms": number(hook.get("duration_ms"))}, call)

    def _tool_denied(self, s, hook, send, helper, call, given, cwd):
        if self._over(s, call):
            send("tool.refused", {"refused_by": "platform"}, call)

    def _batch(self, s, hook, send, helper, call, given, cwd):
        """No hook tells us about a refused or cancelled call, so whatever is still open after its batch is closed here."""
        for i in [i for i, c in s.calls.items() if c.helper == helper]:
            asked = s.calls[i].asked
            self._over(s, i)
            send("tool.refused" if asked else "tool.closed", {"refused_by": "unknown"} if asked else {"outcome": "unknown"}, i, "inferred")
        for request, _ in [r for r in s.loose if r[1] == helper]:
            send("approval.resolved", {"request_id": request, "resolution": "unknown"}, evidence="inferred")
        s.loose = [r for r in s.loose if r[1] != helper]

    def _form(self, s, hook, send, helper, call, given, cwd):
        s.forms.append(str(uuid.uuid4()))
        send("approval.requested", {"request_id": s.forms[-1], "kind": "form", "summary": "Fill in a form"})

    def _form_done(self, s, hook, send, helper, call, given, cwd):
        if s.forms:
            send("approval.resolved", {"request_id": s.forms.pop(0), "resolution": known(hook.get("action"), ANSWERS, "unknown")})

    def _helper_started(self, s, hook, send, helper, call, given, cwd):
        if helper and helper not in s.helpers:
            s.helpers.add(helper)
            send("subagent.started", {"subagent_kind": self._helper_kind(hook)})

    def _helper_ended(self, s, hook, send, helper, call, given, cwd):
        if helper in s.helpers:  # internal helpers of Claude Code end without having started
            s.helpers.discard(helper)
            s.background.discard(helper)
            send("subagent.ended", {"subagent_kind": self._helper_kind(hook)})

    @staticmethod
    def _helper_kind(hook) -> str:
        kind = hook.get("agent_type")
        return kind if isinstance(kind, str) and kind in HELPERS else "custom"  # other names are the user's own words

    def _end_turn(self, s, send, outcome, tasks=None, error_kind=None, interrupted_by=None):
        s.background &= s.helpers
        kinds = [t.get("type") if isinstance(t, dict) else None for t in tasks] if isinstance(tasks, list) else ["subagent"] * len(s.background)
        subagents, commands = kinds.count("subagent"), kinds.count("shell")
        if not isinstance(tasks, list):
            s.helpers = set(s.background)
        elif not subagents:
            s.helpers, s.background = set(), set()
        s.turn, s.calls, s.loose, s.forms = False, {i: c for i, c in s.calls.items() if c.helper in s.helpers}, [], []
        send("turn.ended", {"outcome": outcome, "error_kind": error_kind, "interrupted_by": interrupted_by,
                            "background": {"subagents": subagents, "commands": commands, "other": len(kinds) - subagents - commands}})

    def _stop(self, s, hook, send, *_):
        self._end_turn(s, send, "completed", hook.get("background_tasks"))

    def _stop_failure(self, s, hook, send, *_):
        self._end_turn(s, send, "failed", error_kind=known(hook.get("error"), FAILURES, "unknown"))

    def _interrupt(self, s, hook, send, *_):
        self._end_turn(s, send, "interrupted", interrupted_by=known(hook.get("source"), INTERRUPTERS))

    def _session_end(self, s, hook, send, *_):
        send("session.ended", {"reason": known(hook.get("reason"), END_REASONS, "other")})

    _handlers = {"SessionStart": _session_start, "UserPromptSubmit": _prompt, "PreToolUse": _tool_asked, "PermissionRequest": _permission,
                 "PostToolUse": _tool_done, "PostToolUseFailure": _tool_failed, "PermissionDenied": _tool_denied, "PostToolBatch": _batch,
                 "Elicitation": _form, "ElicitationResult": _form_done, "SubagentStart": _helper_started, "SubagentStop": _helper_ended,
                 "Stop": _stop, "StopFailure": _stop_failure, "Interrupt": _interrupt, "SessionEnd": _session_end}

    # The check: claude agents --json lists the sessions of this user

    def quiet(self, now: float) -> list[str]:
        return [i for i, s in self.open.items() if now - s.seen >= CHECK_EVERY]

    def begin_check(self, now: float) -> tuple[list[str], int]:
        return self.quiet(now), self.store.last

    def checked(self, listed: list, began: tuple[list[str], int], at: float) -> None:
        """listed is what the command printed. Sessions that sent something in the meantime are left alone."""
        quiet, as_of = began
        found = {e.get("sessionId"): e for e in listed if isinstance(e, dict) and type(e.get("pid")) is int}
        for session_id in quiet:
            s = self.open.get(session_id)
            if s is None or s.sequence > as_of:
                continue
            entry = found.get(session_id)
            activity, waiting = "unknown", None
            if entry:
                activity = entry.get("status") if entry.get("status") in ("busy", "idle", "waiting") else "unknown"
                if activity == "waiting":
                    words = str(entry.get("waitingFor")).lower()
                    waiting = next((k for w, k in (("permission", "permission"), ("question", "question"), ("plan", "plan_approval")) if w in words), "other")
            else:
                self.open.pop(session_id)
                self.store.set_session(session_id, s.agent_id, False, at, "gone")
            if entry is None or activity == "idle":
                self.on_over(session_id, entry is None, at)
            s.seen = at
            s.sequence = self.store.add("agent.checked", {"process": "alive" if entry else "gone", "activity": activity, "waiting_for": waiting, "as_of_sequence": as_of},
                                        at, agent_id=s.agent_id, mechanism="check", name="claude agents --json", session_id=session_id)

    def check_soon(self, now: float) -> None:
        """After a reconnection every session is checked at once, except one that has only just spoken and may not be listed yet."""
        for s in self.open.values():
            if now - s.seen > 10:
                s.seen = 0
