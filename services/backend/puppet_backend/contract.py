"""The contract for events and commands, version 1.0 (docs/assessment/05 and 06). Anything not listed here is refused, because the list is a privacy protection."""

from datetime import datetime
from typing import Annotated, Any, Literal, Union, get_args
from uuid import UUID

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, TypeAdapter, create_model, model_validator

VERSION = "1.0"
MAX_EVENT_BYTES = 64 * 1024


def _no_nul(value: str) -> str:
    if "\0" in value:  # PostgreSQL cannot store it
        raise ValueError("contains a NUL character")
    return value


def _real_time(value: str) -> str:
    datetime.fromisoformat(value)
    return value


Text = Annotated[str, StringConstraints(max_length=4000), AfterValidator(_no_nul)]
Id = Annotated[str, StringConstraints(min_length=1, max_length=200), AfterValidator(_no_nul)]
Time = Annotated[str, StringConstraints(pattern=r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$"), AfterValidator(_real_time)]
Count = Annotated[int, Field(ge=0, le=2**53 - 1)]  # the largest whole number a browser can hold exactly
Sequence = Annotated[int, Field(ge=1, le=2**53 - 1)]
Exit = Annotated[int, Field(ge=-(2**53) + 1, le=2**53 - 1)]
Cost = Annotated[float, Field(ge=0, allow_inf_nan=False)]
WaitingKind = Literal["permission", "question", "plan_approval", "form", "other"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Reports(Strict):
    approvals: bool
    usage: bool
    helpers: bool
    checks: bool
    steps: bool
    wake: bool


class Background(Strict):
    subagents: Count
    commands: Count
    other: Count


class FileTarget(Strict):
    path: Text | None
    outside: bool


class HostTarget(Strict):
    host: Text
    outside: bool


Targets = list[FileTarget | HostTarget]


def _payload(kind: str, /, **fields: Any) -> type[Strict]:
    name = "".join(part.capitalize() for part in kind.replace("_", ".").split("."))
    return create_model(name, __base__=Strict, **{field: (kind_of, ...) for field, kind_of in fields.items()})


PAYLOADS: dict[str, type[Strict]] = {kind: _payload(kind, **fields) for kind, fields in {
    "connector.connected": dict(connector_version=Text, first_sequence=Count, last_sequence=Count),
    "heartbeat": dict(last_sequence=Count),
    "connector.disconnected": dict(reason=Literal["paused", "revoked", "uninstalled", "shutdown"]),
    "events.lost": dict(reason=Literal["connector_restarted", "buffer_full", "store_lost"], first_lost_sequence=Sequence | None, lost_count=Count | None),
    "agent.registered": dict(name=Id, project_ref=Id, reports=Reports),
    "agent.disconnected": dict(reason=Literal["by_user", "consent_paused"]),
    "session.started": dict(start_kind=Literal["new", "resumed", "cleared", "forked"], title=Text | None, model=Text | None, previous_session_id=Id | None),
    "session.ended": dict(reason=Literal["user_exit", "replaced", "logout", "other"]),
    "agent.checked": dict(process=Literal["alive", "gone", "unknown"], activity=Literal["busy", "waiting", "idle", "unknown"],
                          waiting_for=WaitingKind | None, as_of_sequence=Count),
    "turn.started": dict(trigger=Literal["prompt", "unknown"]),
    "turn.ended": dict(outcome=Literal["completed", "failed", "interrupted", "cancelled", "unknown"],
                       error_kind=Literal["rate_limit", "authentication", "billing", "server", "output_limit", "request", "unknown"] | None,
                       interrupted_by=Literal["user", "another_agent", "system"] | None, background=Background),
    "task.step_observed": dict(step_ref=Id, status=Literal["added", "completed"]),
    "tool.requested": dict(tool_name=Id, tool_kind=Literal["read", "write", "execute", "network", "delegate", "message", "ask_user", "other"],
                           targets=Targets, input_digest=Id, summary=Text, effects=list[Literal["deletes", "overwrites", "publishes"]],
                           check_kind=Literal["test", "build", "lint", "typecheck"] | None, rule_hits=list[Id],
                           message_to_agent_id=UUID | None, time_limit_ms=Count | None),
    "tool.succeeded": dict(exit_code=Exit | None, result_digest=Id | None, changed_files=list[FileTarget], duration_ms=Count | None),
    "tool.failed": dict(exit_code=Exit | None, error_kind=Literal["exit_code", "time_limit", "not_found", "access", "other"],
                        error_line=Text | None, result_digest=Id | None, duration_ms=Count | None),
    "tool.refused": dict(refused_by=Literal["puppet_master", "platform", "user", "unknown"]),
    "tool.closed": dict(outcome=Literal["detached", "cancelled", "unknown"]),
    "approval.requested": dict(request_id=Id, kind=WaitingKind, summary=Text),
    "approval.resolved": dict(request_id=Id, resolution=Literal["approved", "denied", "answered", "cancelled", "unknown"]),
    "hold.engaged": dict(ends_at=Time),
    "hold.ended": dict(reason=Literal["resumed", "lapsed", "turn_ended", "connector_restarted"]),
    "subagent.started": dict(subagent_kind=Text),
    "subagent.ended": dict(subagent_kind=Text),
    "context.compacted": dict(trigger=Literal["manual", "automatic"]),
    "usage.reported": dict(input_tokens=Count, output_tokens=Count, cache_read_tokens=Count | None, cache_write_tokens=Count | None,
                           cost_usd=Cost | None, model=Text | None),
    "instructions.supplied": dict(command_ids=list[UUID]),
    "command.acknowledged": {},
    "command.handed_over": dict(route=Id),
    "command.finished": dict(status=Literal["succeeded", "failed", "unsupported", "timed_out"], reason=Id | None, confirmed_by=Literal["platform", "connector"]),
}.items()}
LINK_TYPES = {"connector.connected", "heartbeat", "connector.disconnected"}


class Source(Strict):
    mechanism: Literal["hook", "telemetry", "check", "sdk", "connector"]
    name: Id


class Message(Strict):
    schema_version: Literal["1.0"]
    event_id: UUID
    type: str
    stream_id: UUID
    occurred_at: Time
    time_source: Literal["platform", "connector"]
    evidence: Literal["observed", "inferred"]
    source: Source
    synthetic: bool
    synthetic_run_id: Id = None
    payload: Strict

    @model_validator(mode="after")
    def _run_only_when_synthetic(self):
        if self.synthetic_run_id is not None and not self.synthetic:
            raise ValueError("synthetic_run_id needs synthetic true")
        return self


class Event(Message):
    """An optional field is left out, never null."""

    sequence: Sequence
    agent_id: UUID
    session_id: Id = None
    turn_id: Id = None
    subagent_id: Id = None
    platform: Literal["claude_code", "codex", "grok_build", "chatgpt", "custom"] = None
    task_id: Id = None
    tool_call_id: Id = None
    command_id: Id = None
    caused_by: UUID = None


class LostEvent(Event):
    agent_id: UUID = None


def _union(models: dict[str, Any], base) -> TypeAdapter:
    made = [create_model(f"{model.__name__ if isinstance(model, type) else _payload(kind).__name__}Message", __base__=base(kind), type=(Literal[kind], ...), payload=(model, ...)) for kind, model in models.items()]
    return TypeAdapter(Annotated[Union[tuple(made)], Field(discriminator="type")])


EVENTS = _union(PAYLOADS, lambda kind: Message if kind in LINK_TYPES else LostEvent if kind == "events.lost" else Event)


class Reply(Strict):
    schema_version: Literal["1.0"]
    type: str
    payload: Strict


# Commands. A field that is not listed is refused here too.
Typed = Annotated[str, StringConstraints(max_length=2000), AfterValidator(_no_nul)]
Gesture = Annotated[str, StringConstraints(pattern=r"^[a-z_]{1,32}$")]  # chosen by the web client and never interpreted
CheckKind = Literal["test", "build", "lint", "typecheck"]
FinalStatus = Literal["succeeded", "failed", "unsupported", "timed_out"]
Reason = Literal["waiting_for_agent", "waiting_dependency", "nothing_to_hold", "already_held", "not_held", "turn_ended", "nothing_running",
                 "session_changed", "session_ended", "disconnected", "dependency_cancelled", "nothing_to_deliver", "withdrawn", "expired",
                 "no_confirmation", "not_supported", "connector_error"]
REASONS = get_args(Reason)


class AboutEvent(Strict):
    event_id: UUID


class AboutSignal(Strict):
    signal_id: UUID


_FEEDBACK = dict(gesture=Gesture, text=Typed | None, about=AboutEvent | AboutSignal | None, remember=bool)
COMMANDS: dict[str, type[Strict]] = {kind: _payload(kind, **fields) for kind, fields in {
    "feedback.corrective": _FEEDBACK,
    "feedback.positive": _FEEDBACK,
    "task.assign": dict(title=Annotated[str, StringConstraints(min_length=1, max_length=120), AfterValidator(_no_nul)], text=Typed,
                        check_kind=CheckKind | None, depends_on=list[UUID]),
    "message.send": dict(text=Annotated[Typed, StringConstraints(min_length=1)], remember=bool),
    "pause": {},
    "resume": {},
    "disconnect": {},
    "cancel": dict(confirmed=bool),
}.items()}


class Command(Strict):
    command_id: UUID
    type: str
    agent_id: UUID
    session_id: Id | None
    payload: Strict


class IssuedCommand(Command):
    issued_at: Time
    expires_at: Time


def _commands(base: type[Command], prefix: str) -> Any:
    made = [create_model(prefix + model.__name__, __base__=base, type=(Literal[kind], ...), payload=(model, ...)) for kind, model in COMMANDS.items()]
    return Annotated[Union[tuple(made)], Field(discriminator="type")]


# What the web client may ask. signal.mark and classroom.get follow with phases B4 and B3.
REQUESTS = _union({
    "command.send": _commands(Command, "Send"),
    "command.withdraw": _payload("command.withdraw", command_id=UUID),
    "command.mark_effect": _payload("command.mark_effect", command_id=UUID, verdict=Literal["yes", "no"]),
    "task.accept": _payload("task.accept", task_id=UUID),
    "task.reopen": _payload("task.reopen", task_id=UUID),
}, lambda kind: Reply)

REPLIES = _union({kind: _payload(kind, **fields) for kind, fields in {
    "connection.accepted": dict(confirmed_sequence=Count, heartbeat_ms=Count),
    "connection.refused": dict(code=Literal["not_allowed", "revoked", "unsupported_version", "test_mode_off"]),
    "events.confirmed": dict(sequence=Count),
    "events.resend": dict(from_sequence=Sequence, to_sequence=Sequence),
    "event.rejected": dict(event_id=UUID | None, sequence=Sequence | None, field=Text | None,
                           code=Literal["invalid", "unknown_field", "unknown_type", "unknown_agent", "synthetic_mismatch", "id_reused", "too_large"]),
    "command.withdraw": dict(command_id=UUID),
}.items()} | {"command.send": _commands(IssuedCommand, "Issued")}, lambda kind: Reply)


class WaitingFor(Strict):
    kind: WaitingKind
    summary: Text


class CurrentTask(Strict):
    task_id: UUID
    title: Text
    blocked_by: UUID | None
    steps_done: Count
    steps_known: Count


class Capability(Strict):
    level: Literal["supported", "partial", "unsupported"]
    why: Text


State = Literal["idle", "working", "waiting", "held", "failed", "ended", "crashed", "unknown"]


class AgentView(Strict):
    agent_id: UUID
    session_id: Id | None
    name: Text
    platform: str | None
    state: State
    previous_state: State | None
    reason: str
    last_known_state: State | None
    also: list[State]
    possibly_incomplete: bool
    since: Time
    last_evidence_at: Time
    evidence: Literal["observed", "inferred"]
    caused_by: UUID | None
    pause: Literal["none", "requested", "holding"]
    hold_ends_at: Time | None
    helpers_running: Count
    waiting_for: WaitingFor | None
    task: CurrentTask | None
    capabilities: dict[str, Capability]


class TimelineEntry(Strict):
    entry_id: UUID
    at: Time
    agent_id: UUID
    session_id: Id | None
    kind: str
    by: Literal["agent", "user", "system"]
    summary: Annotated[str, StringConstraints(min_length=1, max_length=200)]


class CommandView(Strict):
    command_id: UUID
    type: Literal[tuple(COMMANDS)]
    gesture: Gesture | None
    agent_id: UUID
    session_id: Id | None
    status: Literal["pending", "acknowledged", "succeeded", "failed", "unsupported", "timed_out"]
    reason: Reason | None
    outcome_known: bool
    issued_at: Time
    expires_at: Time | None
    acknowledged_at: Time | None
    handed_over_at: Time | None
    delivered_at: Time | None
    finished_at: Time | None
    confirmed_by: Literal["platform", "connector"] | None
    acted_on: Literal["yes", "no", "unknown"] | None
    late_result: FinalStatus | None


class RequestRejected(Strict):
    code: Literal["invalid_request", "unknown_agent", "not_allowed", "id_conflict", "too_large", "too_many_requests", "unsupported_version", "too_late",
                  "server_error"]
    message: Text
    field: Text | None
    command_id: UUID | None
    can_retry: bool


class Update(Reply):
    rev: Count
    sent_at: Time
    synthetic: bool


UPDATES = _union({
    "agent.state_changed": AgentView,
    "agent.removed": _payload("agent.removed", agent_id=UUID),
    "task.finished": _payload("task.finished", task_id=UUID, agent_id=UUID, basis=Literal["agent_reported", "check_passed", "user_accepted"], at=Time),
    "timeline.added": _payload("timeline.added", agent_id=UUID, replayed=bool, entries=list[TimelineEntry]),
    "command.updated": CommandView,
    "request.rejected": RequestRejected,
    "feedback.effect_observed": _payload(
        "feedback.effect_observed", command_id=UUID, agent_id=UUID, verdict=Literal["yes", "no", "unknown"],
        basis=Literal["signal_raised_again", "call_repeated", "not_repeated", "user_marked", "cannot_tell"], evidence_event_ids=list[UUID], at=Time),
    "ping": _payload("ping"),
}, lambda kind: Update)

parse_event = EVENTS.validate_json
parse_link_reply = REPLIES.validate_json
parse_request = REQUESTS.validate_json
parse_update = UPDATES.validate_json
