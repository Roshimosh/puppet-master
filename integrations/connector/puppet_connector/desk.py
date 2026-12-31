"""Carries out what the user asked for: the commands of docs/assessment/06, at the hooks of Claude Code.

Hooks are answered on many threads and everything else runs on the worker's, so one lock guards what is shared. Two rules matter most:
a fault in here lets the agent go on, and what was handed over is written down first, so that no command is carried out twice.
"""

import logging
import sqlite3
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Callable

from .claude_code import ClaudeCode, identifier
from .hooks import HOOK_LIMIT
from .store import Store, time_text

HOLD_SECONDS = HOOK_LIMIT - 60  # after its limit Claude Code would let the call run
MAX_TEXT = 9_500  # Claude Code hides whatever is above 10,000 characters
IN_A_ROW = 7  # Claude Code lets a turn go on eight times
SAYS = {"message.send": "Message from the user, sent through Puppet Master: ", "feedback.corrective": "Correction from the user, sent through Puppet Master: ",
        "task.assign": "Task from the user, sent through Puppet Master: "}
TEXTS = ("message.send", "feedback.corrective")
ROUTES = {"PostToolUse": "after_tool", "PostToolUseFailure": "after_tool", "UserPromptSubmit": "next_prompt", "Stop": "turn_end"}
TURN_ENDS = ("Stop", "StopFailure", "Interrupt", "SessionEnd")
LAPSED = ("The user paused this session through Puppet Master, and the pause reached its time limit. This action was refused and did not run."
          " Do not retry it. You can carry on with other work.")

CANCELLED = "The user stopped this turn through Puppet Master. This action was refused and did not run."

log = logging.getLogger(__name__)


@dataclass
class Item:
    """A command that is not over yet."""
    command_id: str
    kind: str
    agent_id: str
    session_id: str | None
    payload: dict
    expires: float
    stage: str = "waiting"  # then handed. A pause is over once it holds.
    answered: float | None = None  # when the answer that carries it was sent. None while that is not certain.

    def words(self) -> str:
        title = self.payload["title"] + "\n\n" if self.kind == "task.assign" else ""
        return (SAYS[self.kind] + title + self.payload["text"]).rstrip()


@dataclass
class Hold:
    command_id: str
    agent_id: str
    deadline: float
    waiting: int = 0  # calls that it holds
    over: str | None = None  # why it ended


def refusal(reason: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason}}


THE_END = refusal(CANCELLED) | {"continue": False, "stopReason": CANCELLED}  # to a helper it ends only that helper


class Desk:
    def __init__(self, store: Store, claude: ClaudeCode, submit: Callable[[Callable[[], None]], None], hold_seconds: float = HOLD_SECONDS):
        self._store, self._claude, self._submit = store, claude, submit
        self._hold_seconds = min(hold_seconds, HOLD_SECONDS)
        self._lock = threading.Condition()
        self._turns: dict[str, bool] = {}  # whether a turn runs in a session, as far as its hooks have told
        self._holds: dict[str, Hold] = {}
        self._went_on: dict[str, int] = {}  # how often in a row we kept a turn from ending
        self._cancelled: dict[str, str | None] = {}  # the prompt whose turn was cancelled, for each session
        self._items: dict[str, Item] = {}

    def restarted(self, at: float) -> None:
        """Goes on with what was waiting. What was handed over may have arrived, and nobody can tell any more."""
        for *fields, stage in self._store.commands():
            item = Item(*fields, stage)
            if stage == "holding":
                self._store.set_command(item.command_id, "done")
                self._say("hold.ended", {"reason": "connector_restarted"}, at, item)
                continue
            self._items[item.command_id] = item
            if stage == "handed":
                self._finish(item, "timed_out", "no_confirmation", at)

    def close(self) -> None:
        """Lets every held call go before the connector stops."""
        with self._lock:
            for session in list(self._holds):
                try:
                    self._end_hold(session, "connector_restarted", time.time())
                except sqlite3.Error as e:
                    log.warning("The end of a pause could not be written down: %s", type(e).__name__)
        time.sleep(0.05)  # for the answers

    def forget(self) -> None:
        """After the credential was revoked. The store forgets by itself."""
        with self._lock:
            for hold in self._holds.values():
                hold.over = "resumed"
            self._holds, self._items = {}, {}
            self._lock.notify_all()

    # What is reported. It takes its place behind the hooks that arrived before it.

    def _say(self, kind: str, payload: dict, at: float, about: Item | Hold, session_id: str | None = None, **ids) -> None:
        session_id = session_id or getattr(about, "session_id", None)
        self._submit(lambda: self._store.add(kind, payload, at, agent_id=about.agent_id, name="command", session_id=session_id, **ids))

    def _finish(self, item: Item, status: str, reason: str | None, at: float) -> None:
        self._items.pop(item.command_id, None)
        self._store.set_command(item.command_id, "done")
        self._say("command.finished", {"status": status, "reason": reason, "confirmed_by": "connector"}, at, item, command_id=item.command_id)

    # From the backend, on the worker's thread

    def receive(self, kind: str, p: dict, now: float) -> None:
        with self._lock:
            if kind == "command.withdraw":
                item = self._items.get(p["command_id"])
                if item and item.stage == "waiting":
                    self._finish(item, "failed", "withdrawn", now)
                return
            item = Item(p["command_id"], p["type"], p["agent_id"], p["session_id"], p["payload"], datetime.fromisoformat(p["expires_at"]).timestamp())
            if not self._store.add_command(item.command_id, item.kind, item.agent_id, item.session_id, item.payload, item.expires, now):
                return  # a repeat
            self._items[item.command_id] = item
            self._say("command.acknowledged", {}, now, item, command_id=item.command_id)
            if item.expires <= now:
                return self._finish(item, "timed_out", "expired", now)
            act = self._acts.get(item.kind)
            if act is None:
                return self._finish(item, "unsupported", "not_supported", now)
            if reason := self._unreachable(item) or act(self, item, now):
                self._finish(item, "failed", reason, now)

    def _unreachable(self, item: Item) -> str | None:
        if self._store.disconnected(item.agent_id):
            return "disconnected"
        if item.session_id is None or item.session_id in self._claude.open:
            return None
        if any(s.agent_id == item.agent_id for s in self._claude.open.values()):
            return "session_changed"
        return None if item.kind == "task.assign" else "session_ended"  # a task waits for the next session

    def _waiting(self, session: str, *kinds: str) -> list[Item]:
        return [i for i in self._items.values() if i.kind in kinds and i.stage == "waiting" and i.session_id == session]

    # Each returns the reason when it cannot be done.

    def _pause(self, item: Item, now: float) -> str | None:
        if item.session_id in self._holds or len(self._waiting(item.session_id, "pause")) > 1:
            return "already_held"
        if self._turns.get(item.session_id) is False and not self._claude.open[item.session_id].helpers:
            return "nothing_to_hold"

    def _resume(self, item: Item, now: float) -> str | None:
        requested = self._waiting(item.session_id, "pause")
        if item.session_id in self._holds:
            self._end_hold(item.session_id, "resumed", now)
        elif requested:
            self._finish(requested[0], "failed", "withdrawn", now)
        else:
            return "not_held"
        self._finish(item, "succeeded", None, now)

    def _cancel(self, item: Item, now: float) -> str | None:
        if self._turns.get(item.session_id) is False:
            return "nothing_running"
        if item.session_id in self._holds:
            self._end_hold(item.session_id, "turn_ended", now)  # each held call then finds the cancel

    def _disconnect(self, item: Item, now: float) -> None:
        for session in [i for i, hold in self._holds.items() if hold.agent_id == item.agent_id]:
            self._end_hold(session, "resumed", now)
        for other in [i for i in self._items.values() if i.agent_id == item.agent_id and i is not item]:
            self._give_up(other, "disconnected", now)
        self._say("agent.disconnected", {"reason": "by_user"}, now, item)
        self._submit(lambda: self._claude.disconnect(item.agent_id, now))
        self._finish(item, "succeeded", None, now)

    def _keep(self, item: Item, now: float) -> None:
        """It waits for a hook."""

    _acts = {"pause": _pause, "resume": _resume, "cancel": _cancel, "disconnect": _disconnect, "message.send": _keep, "feedback.corrective": _keep, "task.assign": _keep}

    def tick(self, now: float) -> None:
        with self._lock:
            for item in list(self._items.values()):
                self._expired(item, now)

    def _expired(self, item: Item, now: float) -> bool:
        if item.stage != "waiting" or item.expires > now:
            return False
        self._finish(item, "timed_out", "expired", now)
        return True

    # From the hooks, each on its own thread

    def answer(self, hook: dict, at: float, can_hold: bool, forward: Callable[..., None], gone: Callable[[], bool]) -> dict:
        """The answer to one hook. forward passes it on to the worker, and is called before anything that follows from it is reported."""
        name, session, main = hook.get("hook_event_name"), identifier(hook.get("session_id")), hook.get("agent_id") is None
        if name == "UserPromptSubmit":
            self._went_on.pop(session, None)
        if name in ("UserPromptSubmit", *TURN_ENDS):
            self._cancelled.pop(session, None)
        elif name == "PreToolUse" and session in self._cancelled and self._cancelled[session] == identifier(hook.get("prompt_id")):
            forward(False)  # another call of a turn that is over
            return THE_END
        if name in ("UserPromptSubmit", "PreToolUse") and main:
            self._turns[session] = True
        if session is None or not (self._items or self._holds):
            if name in TURN_ENDS:
                self._turns[session] = False
            forward()
            return {}
        if not self._lock.acquire(timeout=1):  # something is stuck, and the agent must not wait for it
            forward()
            return {}
        try:
            if main and name not in ("StopFailure", "Interrupt", "SessionEnd"):
                self._confirm(session, at)
            if name == "PreToolUse":
                return self._call(hook, session, at, can_hold, forward, gone)
            may_speak = main and name in ROUTES and hook.get("is_interrupt") is not True
            if name == "Stop" and (self._waiting(session, "cancel") or self._went_on.get(session, 0) >= IN_A_ROW):
                may_speak = False
            if may_speak and (given := self._texts(session, at)):
                return self._hand(name, session, given, at, forward)
            forward()
            if name in TURN_ENDS:
                self._turn_over(session, at)
            if name == "SessionEnd":
                self._session_over(session, at)
            if name == "Stop" and may_speak and (task := self._task(session, at)):
                return self._hand(name, session, [task], at)
            return {}
        finally:
            self._lock.release()

    def _call(self, hook: dict, session: str, at: float, can_hold: bool, forward, gone) -> dict:
        call, hold = identifier(hook.get("tool_use_id")), self._holds.get(session)
        pause = next((i for i in self._waiting(session, "pause") if not self._expired(i, at)), None)
        forward()
        if any([not self._expired(i, at) for i in self._waiting(session, "cancel")]):
            return self._cut(hook, session, call)
        if pause and not can_hold:
            self._finish(pause, "failed", "not_supported", at)
        elif pause and hold is None:
            hold = self._holds[session] = Hold(pause.command_id, pause.agent_id, at + self._hold_seconds)
            self._say("hold.engaged", {"ends_at": time_text(hold.deadline)}, at, pause, tool_call_id=call)
            self._finish(pause, "succeeded", None, at)
            self._store.set_command(pause.command_id, "holding")  # so that a restart can say that the hold was lost
        if hold is None or not can_hold:
            return {}
        hold.waiting += 1
        while hold.over is None:
            left = hold.deadline - time.time()
            if left <= 0:
                self._end_hold(session, "lapsed", time.time())
            elif gone():
                if hold.waiting == 1:  # the last call has vanished, so nothing is held any more
                    self._end_hold(session, "turn_ended", time.time())
                break
            else:
                self._lock.wait(min(left, 1))
        hold.waiting -= 1
        if hold.over == "lapsed":
            now = time.time()
            self._submit(lambda: self._claude.refused(session, call, identifier(hook.get("agent_id")), now))
            return refusal(LAPSED)
        if self._waiting(session, "cancel") or session in self._cancelled:
            return self._cut(hook, session, call)
        return {}

    def _cut(self, hook: dict, session: str, call: str | None) -> dict:
        """Refuses a call because of a cancel. The turn itself ends with a call of the agent, not of a helper."""
        cancel, helper, now = next(iter(self._waiting(session, "cancel")), None), identifier(hook.get("agent_id")), time.time()
        ends_turn = cancel is not None and hook.get("agent_id") is None
        if ends_turn:
            self._store.set_command(cancel.command_id, "handed")
            cancel.stage = "handed"
            self._cancelled[session] = identifier(hook.get("prompt_id"))
            self._say("command.handed_over", {"route": "refusal"}, now, cancel, command_id=cancel.command_id)
        self._submit(lambda: self._claude.refused(session, call, helper, now, ends_turn))
        if ends_turn:
            self._finish(cancel, "succeeded", None, now)
            self._turn_over(session, now)
        return THE_END

    def _texts(self, session: str, at: float) -> list[Item]:
        """What fits into one answer, the oldest first."""
        given, room = [], MAX_TEXT
        for item in self._waiting(session, *TEXTS):
            if not self._expired(item, at):
                room -= len(item.words()) + 2
                if room < 0:
                    break
                given.append(item)
        return given

    def _task(self, session: str, at: float) -> Item | None:
        """The next task of the agent, whichever session it was given in."""
        s = self._claude.open.get(session)
        return next((i for i in list(self._items.values()) if s and i.kind == "task.assign" and i.stage == "waiting" and i.agent_id == s.agent_id
                     and not self._expired(i, at)), None)

    def _hand(self, name: str, session: str, given: list[Item], at: float, forward: Callable[..., None] | None = None) -> dict:
        for item in given:
            self._store.set_command(item.command_id, "handed")
            item.stage, item.session_id = "handed", session
        if forward:
            forward(name != "Stop")  # with a message, a Stop does not end the turn
        for item in given:
            self._say("command.handed_over", {"route": ROUTES[name]}, at, item, command_id=item.command_id)
            if item.kind == "task.assign":
                self._submit(lambda: self._claude.task_started(session, item.command_id, at))
        if name == "Stop":
            self._turns[session] = True
            self._went_on[session] = self._went_on.get(session, 0) + 1
        return {"hookSpecificOutput": {"hookEventName": name, "additionalContext": "\n\n".join(i.words() for i in given)}}

    def written(self, hook: dict, since: float) -> None:
        """The answer to this hook has been written completely. since is when that began."""
        with self._lock:
            for item in self._items.values():
                if item.stage == "handed" and item.answered is None and item.session_id == hook.get("session_id"):
                    item.answered = since
            self._lock.notify_all()

    def _confirm(self, session: str, at: float) -> None:
        """Another hook after our complete answer shows that Claude Code carried on past it."""
        handed = [i for i in self._items.values() if i.stage == "handed" and i.session_id == session]
        if handed:  # the next hook can be faster than the thread that wrote the answer
            self._lock.wait_for(lambda: all(i.answered for i in handed), 0.2)
        for item in handed:
            if item.answered and item.answered <= at and item.command_id in self._items:
                self._finish(item, "succeeded", None, at)

    def _end_hold(self, session: str, reason: str, at: float) -> None:
        hold = self._holds.pop(session)
        hold.over = reason
        self._lock.notify_all()  # first, so that a failing disk cannot keep a call waiting
        self._store.set_command(hold.command_id, "done")
        self._say("hold.ended", {"reason": reason}, at, hold, session)

    def _turn_over(self, session: str, at: float) -> None:
        self._turns[session] = False
        if session in self._holds:
            self._end_hold(session, "turn_ended", at)
        for item in self._waiting(session, "pause", "cancel"):
            self._finish(item, "failed", "turn_ended", at)

    def _session_over(self, session: str, at: float) -> None:
        self._turns.pop(session, None)
        self._went_on.pop(session, None)
        for item in [i for i in self._items.values() if i.session_id == session and (i.kind, i.stage) != ("task.assign", "waiting")]:
            self._give_up(item, "session_ended", at)

    def _give_up(self, item: Item, reason: str, at: float) -> None:
        """What was handed over may have arrived."""
        if item.stage == "handed":
            self._finish(item, "timed_out", "no_confirmation", at)
        else:
            self._finish(item, "failed", reason, at)

    def checked(self, session: str, over: bool, at: float) -> None:
        """The list of sessions showed that a turn, or the whole session, ended without a hook."""
        with self._lock:
            self._turn_over(session, at)
            if over:
                self._session_over(session, at)
