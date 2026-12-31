"""The state of one agent (docs/assessment/05, sections 4 and 7).

Events change a few separate facts, and the state is the first line of the list in section 4 that is true.
There is no clock here: every call is given the time.
"""

from datetime import datetime, timedelta

# Document 05, "Time limits". Proposed starting values, not measurements.
HEARTBEAT = timedelta(seconds=5)
CONNECTOR_SILENT = timedelta(seconds=15)
AGENT_SILENT = timedelta(seconds=120)
TOOL_EXTRA = timedelta(seconds=60)
TOOL_WITHOUT_LIMIT = timedelta(minutes=10)
QUIET_WITHOUT_CHECKS = timedelta(minutes=30)

# These come from the connector, so they do not show that the agent is there.
NOT_FROM_THE_AGENT = {"agent.registered", "events.lost", "instructions.supplied",
                      "command.acknowledged", "command.handed_over", "command.finished"}
CLEARS_INCOMPLETE = {"session.started", "session.ended", "turn.started", "turn.ended", "agent.checked"}
TOOL_ENDS = {"tool.succeeded", "tool.failed", "tool.refused", "tool.closed"}


class AgentState:
    def __init__(self, checks: bool, now: datetime):
        self.checks = checks  # whether the platform can be asked if the agent is alive
        self.incomplete = False
        self.link, self.link_since = "live", now
        self.shared, self.unshared_at = True, now
        self.frozen = None  # the last state we were sure of, while the link is not live
        self.session_id, self.old_sessions = None, set()
        self.last_seen = now
        self._new_session()
        self.state, self.reason = self._pick(now)
        self.previous, self.since, self.caused_by, self.evidence = None, now, None, "observed"

    def _new_session(self, session_id=None):
        if self.session_id is not None:
            self.old_sessions.add(self.session_id)
        self.old_sessions.discard(session_id)
        self.session_id = session_id
        self.closed = None  # the state and reason, once the session is over
        self.turn_open, self.helpers, self.hold = False, 0, None
        self.resting = ("idle", "session_open")  # shown when nothing is running
        self.tools = {}  # open calls: time of the request, its limit, helper
        self.done_calls = set()  # calls of this turn that are over
        self.requests = {}  # what the user has to answer, oldest first

    def apply(self, event: dict, at: datetime) -> None:
        kind = event["type"]
        self._settle(at)  # a limit may have passed before this event
        inferred = event["evidence"] == "inferred"
        if kind == "events.lost":
            self.incomplete = True
        elif kind == "agent.disconnected":
            self.frozen = self._known()[0]
            self.shared, self.unshared_at = False, at
        elif kind not in NOT_FROM_THE_AGENT and self._belongs(kind, event.get("session_id")):
            payload = event["payload"]
            if payload.get("process") != "unknown":  # a check that failed shows nothing
                self.last_seen = max(self.last_seen, at)
                if not self.shared:
                    self.shared = True
                    self.frozen = None if self.link == "live" else self.frozen
            if kind in CLEARS_INCOMPLETE:
                self.incomplete = False
            inferred |= bool(self._change(kind, event, payload, at))
        self._settle(at, event["event_id"], "inferred" if inferred else "observed")

    def set_link(self, link: str, at: datetime) -> None:
        """live, connector_silent, catching_up or disconnected"""
        self._settle(at)
        if link == "live":
            self.frozen = None if self.shared else self.frozen
        elif self.link == "live" and self.shared:
            self.frozen = self._known()[0]
        if link != self.link:
            self.link, self.link_since = link, at
        self._settle(at)

    def view(self, now: datetime) -> dict:
        """The part of AgentView that comes from events. Times are datetimes."""
        self._settle(now)
        unknown, request = self.state == "unknown", next(iter(self.requests.values()), None)
        conditions = [s for s, true in self._conditions() if true and s != self.state]
        return {
            "session_id": self.session_id, "state": self.state, "previous_state": self.previous, "reason": self.reason,
            "last_known_state": (self.frozen or self._known()[0]) if unknown else None,
            "also": [] if unknown or self.closed else conditions,
            "possibly_incomplete": self.incomplete, "since": self.since, "last_evidence_at": self.last_seen,
            "evidence": self.evidence, "caused_by": self.caused_by,
            "pause": "holding" if self.hold else "none", "hold_ends_at": self.hold and self.hold["ends_at"],
            "helpers_running": 0 if self.closed else self.helpers,
            "waiting_for": request and {"kind": request["kind"], "summary": request["summary"]},
        }

    # Which state it is

    def _conditions(self):
        yield "held", self.hold is not None
        yield "waiting", bool(self.requests)
        yield "working", self.turn_open or self.helpers > 0
        yield "failed", self.resting[0] == "failed"

    def _known(self) -> tuple[str, str]:
        """The state without asking whether we can still see the agent."""
        if self.closed:
            return self.closed
        state = next((s for s, true in self._conditions() if true), "idle")
        return state, {"held": "hold", "waiting": next(iter(self.requests.values()), {}).get("kind"),
                       "working": "turn_running" if self.turn_open else "helpers_running"}.get(state, self.resting[1])

    def _pick(self, now: datetime) -> tuple[str, str]:
        if self.closed:
            return self.closed
        if not self.shared:
            return "unknown", "disconnected"
        if self.link != "live":
            return "unknown", self.link
        silent = self._silent_at()
        return ("unknown", "agent_silent") if silent and now >= silent else self._known()

    def _silent_at(self) -> datetime | None:
        if self.hold:
            return None  # our own waiting hook shows that the agent is there
        if self.checks:
            return self.last_seen + AGENT_SILENT
        if self._known()[0] != "working":
            return self.last_seen + QUIET_WITHOUT_CHECKS
        return max([self.last_seen + AGENT_SILENT] + [
            asked + (timedelta(milliseconds=limit) + TOOL_EXTRA if limit is not None else TOOL_WITHOUT_LIMIT)
            for asked, limit, _ in self.tools.values()])

    def _settle(self, now: datetime, event_id=None, evidence="inferred") -> None:
        state, reason = self._pick(now)
        if (state, reason) == (self.state, self.reason):
            return
        if event_id is None and state == "unknown":
            now = self._silent_at() if reason == "agent_silent" else self.link_since if self.shared else self.unshared_at
        if state != self.state:
            self.previous, self.since = self.state, now
        self.state, self.reason, self.caused_by, self.evidence = state, reason, event_id, evidence

    # What an event changes

    def _belongs(self, kind: str, session_id: str | None) -> bool:
        """Whether an event is about the present session. A session never seen before replaces it, because its start was lost."""
        if kind == "session.started" or (session_id is not None and session_id != self.session_id and session_id not in self.old_sessions):
            self._new_session(session_id)
            return True
        if session_id not in (None, self.session_id):
            return False
        # After the end nothing counts, except a late goodbye that explains why the process was gone.
        return self.closed is None or (kind == "session.ended" and self.closed[1] in ("process_gone", "process_closed"))

    def _change(self, kind: str, event: dict, payload: dict, at: datetime) -> bool | None:
        """Returns True when the new state is our own conclusion."""
        call, helper = event.get("tool_call_id"), event.get("subagent_id")
        if kind == "turn.started":
            self._close_turn(self.helpers)
            self.turn_open, self.resting, self.done_calls = True, ("idle", "turn_finished"), set()
        elif kind == "turn.ended":
            outcome = payload["outcome"]
            self.resting = (("failed", payload.get("error_kind") or "unknown") if outcome == "failed"
                            else ("idle", outcome if outcome in ("interrupted", "cancelled") else "turn_finished"))
            self._close_turn(payload["background"]["subagents"])
        elif kind == "tool.requested":
            if call in self.done_calls or call in self.tools:
                return
            if helper is None and not self.turn_open:  # the agent carried on after all
                self.turn_open, self.resting = True, ("idle", "turn_finished")
            self.tools[call] = at, payload.get("time_limit_ms"), helper
        elif kind in TOOL_ENDS:
            self.tools.pop(call, None)
            if call is not None:
                self.done_calls.add(call)
                self._drop_requests(lambda r: r["call"] == call)
        elif kind == "approval.requested":
            if call is None or call not in self.done_calls:
                self.requests.pop(None, None)  # the request that a check could only guess at
                self.requests[payload["request_id"]] = {"kind": payload["kind"], "summary": payload.get("summary", ""), "call": call, "helper": helper}
        elif kind == "approval.resolved":
            self.requests.pop(payload["request_id"], None)
        elif kind == "subagent.started":
            self.helpers += 1
        elif kind == "subagent.ended":
            self.helpers = max(0, self.helpers - 1)
            if helper is not None:
                self._drop_requests(lambda r: r["helper"] == helper)
                self.tools = {c: t for c, t in self.tools.items() if t[2] != helper}
        elif kind == "hold.engaged":
            self.hold = {"ends_at": payload.get("ends_at")}
        elif kind == "hold.ended":
            self.hold = None
        elif kind == "session.ended":
            self.closed = "ended", "closed_mid_work" if self.turn_open or self.helpers else "closed"
            self._clear_open()
        elif kind == "agent.checked":
            return self._checked(payload)

    def _checked(self, payload: dict) -> bool | None:
        activity = payload["activity"]
        if payload["process"] == "gone":
            self.closed = ("crashed", "process_gone") if self.turn_open else ("ended", "process_closed")
            self._clear_open()
        elif payload["process"] == "unknown" or self.hold:  # during a hold a check says busy whatever happens
            return
        elif activity == "idle" and (self.turn_open or self.helpers or self.requests):
            self.resting = "idle", "missed_end"
            self._close_turn(0)
            return True
        elif activity in ("busy", "waiting"):
            if activity == "busy":
                self.requests.clear()
            elif not self.requests:
                self.requests[None] = {"kind": payload.get("waiting_for") or "other", "summary": "", "call": None, "helper": None}
            if not self.turn_open and not self.helpers:
                self.turn_open, self.resting = True, ("idle", "turn_finished")

    def _close_turn(self, helpers: int) -> None:
        """Whatever the turn left open is over, except what a helper that is still running has open."""
        self.done_calls |= {c for c, t in self.tools.items() if not (helpers and t[2])}
        self.tools = {c: t for c, t in self.tools.items() if helpers and t[2]}
        self._drop_requests(lambda r: not (helpers and r["helper"]))
        self.turn_open, self.helpers, self.hold = False, helpers, None

    def _clear_open(self) -> None:
        self.requests, self.tools, self.hold = {}, {}, None  # turn_open stays, for a late goodbye after a crash

    def _drop_requests(self, gone) -> None:
        self.requests = {i: r for i, r in self.requests.items() if not gone(r)}
