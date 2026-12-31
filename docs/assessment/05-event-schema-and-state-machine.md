# 05 Agent event schema and state machine

Contract version 1.0, 2027-01-01. Writer: Developer 2's side. Reviewers: Developer 1's side and the simulator.

Both developers have approved this contract, on the condition that it includes the five changes in the game side's note 20270101-contract-answer.md, which it now does. One rule is newer than that agreement and waits for the game side to confirm it: when a hold runs out, only the waiting call is refused and the turn goes on (D-B18). It starts from the simulator's provisional contract, and section 11 lists what was accepted, changed and rejected. Commands are in document 06. In the first release every message is JSON over a WebSocket, on both links, but nothing here depends on that.

Sections 1 to 3 are what document 08 needs first, and the rest says how those answers are produced. This document defines states, moments, fields and formats. How they look is for Developer 1 to define in document 08. Claims are marked with their source: S1 to S4 are official pages, D1 is Developer 1's spike research on macOS, and W is our own spike on Windows. All are listed at the end.

In the first release every agent is a session that the user opened. Sessions started by Puppet Master itself come in the second release, so nothing here depends on them.

## 1. The states

A student is always in exactly one state. A state lasts until something real ends it. There are eight.

| State | What it means | The real signal behind it on Claude Code | Strength |
|---|---|---|---|
| idle | The session is open and nothing is running | Stop or Interrupt, after which no helper is running. Or a new SessionStart. | Good |
| working | A turn is running, or a helper it started is still running | UserPromptSubmit, PreToolUse, SubagentStart, or a check that says busy | Good |
| waiting | It cannot go on until the user approves or answers something | PermissionRequest, Elicitation, a question tool, or a check that says waiting | Good to enter, weak to leave. See problem 1. |
| held | Puppet Master is holding a tool call because the user asked for a pause | Our own hook is keeping a real tool call waiting (90 seconds in W) | Good |
| failed | The last turn was ended by an error, and nothing has started since | StopFailure | Narrow. See problem 2. |
| ended | The session is closed. This says nothing about whether the work was good. | SessionEnd, or the process has gone while nothing was running | Good |
| crashed | The process disappeared in the middle of work | A check no longer lists the session, a turn was open, and there was no SessionEnd (seen in D1 and W) | Good where a check exists. See problem 3. |
| unknown | We cannot see the agent, so we do not say what it is doing | A time limit passed without any signal, or sharing was stopped | By definition |

Idle, crashed and lost connection are therefore three different things. Idle is a live process that finished its turn. Crashed is a missing process that had not. Lost connection is unknown, with a reason that says which connection was lost.

Unknown always carries one reason, and the last state we were sure of, which is shown as "last seen" and never as the present.

| Reason | What it means | Needs the user's attention |
|---|---|---|
| connector_silent | Puppet Master cannot reach the connector. The agent may still be working. | Yes |
| agent_silent | The connector is running, but this agent has gone quiet and could not be checked | Yes |
| browser_disconnected | This page has lost its connection. The browser decides this one by itself. | Yes, for every agent |
| catching_up | The connection is back and stored events are being read | Yes, until it clears |
| disconnected | Sharing was stopped or paused on purpose. The agent may still be running. | No |

Silence and a clean disconnect are the same state, because in both cases we cannot see the agent. They have different reasons, because only silence deserves the user's attention. The reason must therefore reach the user, and not only the state.

Losing the connector does not stop the agent (D1). The interface must never suggest that it does.

## 2. Signals and moments are not states

A signal is a judgement about behaviour, such as a loop. It sits on top of the state, can last through several states and is cleared on its own terms. A working student can have two signals and still be working. Document 07 defines the ten kinds. A signal without the identifiers of its evidence is invalid.

A moment is something that happened once. It is sent once, while it is live. It is never sent again after a reconnection, and the browser ignores one that is more than 10 seconds old.

| Moment | Real signal | Limits |
|---|---|---|
| tool_failed | PostToolUseFailure | One failed call is normal work, and not the failed state |
| turn_finished | Stop, with no helper running | The agent stopped talking. It is not proof that a task is done. |
| agent_message | A call to the SendMessage tool | The other student is known only if it is connected here and the connector can match the name to one session (B-A-08) |
| task.finished | Its own update type. See below. | The basis must be shown |

A finish is a moment and not a state. After it, the agent really is idle, or already busy with something else, and a lasting "finished" would hide that. The finished task stays in the agent's record.

No platform tells us that a task is done. The backend therefore decides task.finished, only for tasks assigned through Puppet Master, and says why. With user_accepted, the user pressed accept. With check_passed, the task named a check, such as the tests, and we recorded that check passing after the last recorded file change. With agent_reported, the turn for the task ended without an error, which is only the agent's word. A stopped background session still read done 3 seconds later (D1), so agent_reported is weaker than the other two and must not be presented as their equal.

A cancelled task is never reported as finished. It produces no task.finished at all, only a state of idle with the reason cancelled and the result of the command.

### No progress percentage

No platform reports one, and the contract has no field for one. What Claude Code can show is the agent's own list of steps, where that feature is available. The agent view therefore has steps_done and steps_known. The second number can grow, so a percentage worked out from them could fall.

## 3. Every row of the behaviour table in the brief

| Behaviour in the brief | Kind | Driven by | Honest limit |
|---|---|---|---|
| Executing a task | State | working | We see turns and tools, not thinking. In a long quiet stretch it stays working only while a check says busy. |
| Awaiting approval | State | waiting | It may last for up to a minute after the user has answered |
| Idle | State | idle | It is not the same as unknown |
| Encountering an error | State and moment | failed for a turn that ended in an error, tool_failed for one failed call | The two differ in weight. One failed call is normal. |
| Repetitive loop | Signal | repetitive_tool_use | The state is usually still working |
| Deviating from instructions | Signal | task_deviation | Rules can prove a forbidden tool or folder. Straying from the goal is only an opinion, and is marked as less certain. |
| Conflicting outputs | Signal between two agents | conflicting_outputs | Needs both agents connected and in the same project |
| Communicating with another agent | Moment | agent_message | See section 2. A conversation has no end signal. |
| Successfully completing a task | Moment | task.finished with user_accepted or check_passed | The end of a turn alone must not trigger it |
| Exceptional performance | Signal | positive_deviation | Rare and slow by design. See document 07. |

The brief has no row for held, crashed, ended or unknown. They are real states, so document 08 has to cover them too.

### Problems with the signals

1. There is no hook for a permission prompt being approved. The next hook is PostToolUse, when the tool has finished, so an approved ten-minute command would look as if it were still waiting for ten minutes. Two documented sources fill the hole: the tool_decision telemetry event (S2), if the user has allowed telemetry, and the check, claude agents --json (S3). If a platform has neither, the state stays waiting until the tool finishes.
2. Failed means only that the model service failed: a rate limit, a sign-in problem, a server fault and similar (S1). A run that produces wrong work, or an agent that gives up, sends Stop like any other. No signal exists for "the task failed".
3. Crashed needs a check. On a platform without one, a killed agent and a quiet one look the same, and both become unknown.
4. Ended is not finished. Nothing says that the agent did what it was asked.

## 4. How a state is entered and left

Several conditions are often true at once. For example, a helper can be waiting for approval while the main agent works. The backend therefore does not move from state to state. It keeps a few separate facts and picks the first line of this list that is true.

| Order | State | True when | Entered by | Left by |
|---|---|---|---|---|
| 1 | ended | The session ended, or a check found the process gone with no turn open | session.ended, agent.checked | session.started |
| 2 | crashed | A check found the process gone with a turn open | agent.checked | session.started, or a late session.ended, which makes it ended |
| 3 | unknown | Sharing was stopped, the connector is silent or catching up, or the silence limit has passed | connector.disconnected, agent.disconnected, or a clock | The connection returning and catching up, and an event from the agent or a check that finds it |
| 4 | held | A hold has started and not ended | hold.engaged | hold.ended |
| 5 | waiting | At least one request is open | approval.requested, or a check that says waiting | approval.resolved for the last one, or a fallback from section 7 |
| 6 | working | A turn is open or a helper is running | turn.started, tool.requested, subagent.started | turn.ended with no helper left, or the last subagent.ended |
| 7 | failed | The last turn ended with outcome failed | turn.ended | turn.started, tool.requested |
| 8 | idle | None of the above | session.started, turn.ended | turn.started |

Ended and crashed come before unknown because they are facts about the past, which do not go stale. Unknown comes before the rest because those claim something about the present. Held comes before waiting because it is the user's own act, and the way out of it is in the classroom. Waiting comes before working because only the user can clear it.

The other conditions that are true are sent in a field called also. A held student that is also waiting for approval has state held, and also contains waiting. Both matter to the user, because approving that call lets it run: it had already passed our hook when the hold began.

A task that depends on another agent's unfinished task is not a state. We have not given it to the agent yet, so the agent is truly idle, or is working on something else. It is shown as idle with the reason waiting_dependency and a field that names the task it waits for.

### Time limits

These are proposed starting values, not measurements. They belong in one settings file.

| Limit | Value |
|---|---|
| Heartbeat from the connector | Every 5 seconds |
| Connector counted as silent | 15 seconds |
| Check on a quiet open session | After 60 seconds, then every 60. Also at once after events.lost and after a reconnection. |
| Agent silent, where checks work | 120 seconds without an event or a check |
| Agent silent, no checks, turn open, no tool running | 120 seconds |
| Agent silent, no checks, tool running | The tool's own limit plus 60 seconds, or 10 minutes if it has none |
| Agent silent, no checks, idle or waiting | 30 minutes |
| Agent silent while held | Never. Our own waiting hook shows that the agent is there. |

One check covers every session, so its cost does not grow with the class. The cost of starting the Claude Code program once a minute on a small computer has not been measured (B-A-04).

### Pausing has two steps

When the user asks for a pause, the state does not change. The field pause becomes requested. Only when our hook is really keeping a call waiting does the connector send hold.engaged, and only then is the state held and pause holding. If the turn ends first, the student was never held.

During a hold the check says busy, as it does for ordinary work (W). A check can therefore never end a hold. While a hold lasts, a check proves only that the process is alive, or that it has gone.

When a hold reaches its limit, the connector refuses the waiting call. Developer 2 has decided this. Without the refusal the call would run once the hook's own time limit passed, and the pause would be lost without a sign (W). Only that call is refused. The turn goes on, so the student is working again, and the agent may do other things (D-B18). The user must therefore be told that the hold has run out. hold.ended with the reason lapsed carries that. If the connector itself fails during a hold, the call goes ahead and the agent carries on.

### How unknown is entered when events simply stop

No event can announce silence, so a clock has to. There are three, one for each link in the chain.

The connector watches the agent. After 60 quiet seconds it runs a check. Busy keeps the student working. Idle means that we missed the end of the turn, so the student becomes idle, marked inferred. A missing session means ended or crashed. If the check itself fails, the silence limit passes and the student becomes unknown.

The backend watches the connector. Three missed heartbeats make every agent on it unknown. A heartbeat proves only that the connector is alive. If it also kept the agent alive, a killed agent would work for ever beside a healthy connector, which is why there are two clocks here.

The browser watches the backend. If no message, not even a ping, arrives for the time given in fresh_for_ms, the browser shows everyone as unknown with browser_disconnected. Only the browser can do this, because the connection that would carry the news is gone.

A quiet turn is not always a problem. A long answer or a long command sends nothing until it ends. Whether the quiet is unusual is a question for the execution time signal in document 07, and it does not change the state.

## 5. Two streams and one envelope

Raw events go from the connector to the backend and say what was seen, in terms that belong to no single platform. Derived updates go from the backend to the browser and carry finished answers. The browser never works out a state, and the connector never sends one.

Hooks carry no time and no sequence number (S1), so the connector stamps both on arrival. Matching hooks run in parallel, so the order of parallel calls is only the order in which they arrived.

| Field | Type | Need | Meaning |
|---|---|---|---|
| schema_version | string | yes | 1.0 |
| event_id | UUID | yes | Unique. Used to drop duplicates. |
| type | string | yes | One of the types in section 6 |
| stream_id | UUID | yes | The connector's stored stream. A new one is made only if that store is lost. |
| sequence | integer | yes | Starts at 1 in each stream and rises by exactly 1. The three link messages have none. |
| occurred_at | UTC time | yes | When it happened, as well as we know |
| time_source | string | yes | platform or connector |
| evidence | string | yes | observed, or inferred when we concluded it from something else |
| source | object | yes | mechanism (hook, telemetry, check, sdk or connector) and name, the platform's own name for the signal |
| synthetic | boolean | yes | See section 9 |
| payload | object | yes | The fields for the type |
| agent_id | UUID | opt | The student. It keeps its identifier across sessions. Required on everything except link messages and events.lost. |
| session_id | string | opt | One session of the agent |
| turn_id | string | opt | From a prompt to the end of the reply |
| subagent_id | string | opt | Set when a helper caused the event |
| platform | string | opt | claude_code, codex, grok_build, chatgpt or custom |
| task_id, tool_call_id, command_id | string | opt | Links to related records |
| caused_by | UUID | opt | The event that led to this one |
| synthetic_run_id | string | opt | Only with synthetic true |

Times are UTC in ISO 8601 form with milliseconds and a final Z. The backend adds received_at. The tenant comes only from the credentials of the connection. An event that contains a tenant, or any field not listed here, is rejected.

Helpers are not separate agents in the first release. Their events belong to the parent and carry subagent_id.

### What the backend sends to the connector

Each message on the link is one JSON object. The first one from the connector is connector.connected, and nothing else is accepted before it. Messages from the backend have schema_version, type and payload.

| Type | Payload | Meaning |
|---|---|---|
| connection.accepted | confirmed_sequence, heartbeat_ms | The connector sends everything after confirmed_sequence. It is 0 for a new stream. |
| connection.refused | code | not_allowed, revoked, unsupported_version or test_mode_off. The link is then closed. |
| events.confirmed | sequence | Everything up to and including this number is stored or rejected, and may be deleted from the queue |
| events.resend | from_sequence, to_sequence | These are missing. The connector sends them again, or events.lost in their place. |
| event.rejected | event_id, sequence, code, field | invalid, unknown_field, unknown_type, unknown_agent, synthetic_mismatch, id_reused or too_large. The event is not sent again. |
| command.send, command.withdraw | See document 06 | |

When the connector has dropped events, events.lost takes the last of their sequence numbers and names the first in first_lost_sequence, so one event covers the whole gap. When it only knows that it was not running, no number is missing: events.lost then takes the next new number, and first_lost_sequence is null. If neither the events nor events.lost arrive in time, the backend counts the missing numbers as lost and confirms past them. An event must not be larger than 64 KB, which is a proposed limit.

agent_id is made by the connector when the user gives consent. agent.registered is sent again when the name or reports change, and then replaces the earlier values.

## 6. Raw event types

Need says yes for always present and null for always present but possibly null. Fields marked "details" are null unless the user has turned on the details level of consent for that agent. Document 10 defines both levels. A type with no payload fields is listed with a dash.

| Event | Payload field | Type | Need | Meaning |
|---|---|---|---|---|
| connector.connected | connector_version | string | yes | Link message. First on every connection. |
| connector.connected | first_sequence | integer | yes | The oldest event it can still send |
| connector.connected | last_sequence | integer | yes | The newest event it holds |
| heartbeat | last_sequence | integer | yes | Link message. Reveals a loss at the end of the stream. |
| connector.disconnected | reason | string | yes | Link message, on a clean exit only: paused, revoked, uninstalled or shutdown |
| events.lost | reason | string | yes | connector_restarted, buffer_full or store_lost |
| events.lost | first_lost_sequence | integer | null | The first number this event stands for. Null when no number is missing. |
| events.lost | lost_count | integer | null | Null when nobody knows |
| agent.registered | name | string | yes | The label the user confirmed when giving consent |
| agent.registered | project_ref | string | yes | A keyed fingerprint of the project folder. Two agents in one project have the same one. |
| agent.registered | reports | object | yes | Booleans for what this agent can report: approvals, usage, helpers, checks, steps. And wake, for whether it can be reached while idle. |
| agent.disconnected | reason | string | yes | by_user or consent_paused. Sharing of this one agent has stopped. |
| session.started | start_kind | string | yes | new, resumed, cleared or forked |
| session.started | title | string | null | Details. The session's name, if the user gave it one. |
| session.started | model | string | null | Where the platform says |
| session.started | previous_session_id | string | null | The session of the same agent that it replaces |
| session.ended | reason | string | yes | user_exit, replaced, logout or other |
| agent.checked | process | string | yes | alive, gone or unknown |
| agent.checked | activity | string | yes | busy, waiting, idle or unknown |
| agent.checked | waiting_for | string | null | A kind from approval.requested |
| agent.checked | as_of_sequence | integer | yes | The last event held when the check began |
| turn.started | trigger | string | yes | prompt or unknown. It never claims that a person typed. |
| turn.ended | outcome | string | yes | completed, failed, interrupted, cancelled or unknown |
| turn.ended | error_kind | string | null | rate_limit, authentication, billing, server, output_limit, request or unknown |
| turn.ended | interrupted_by | string | null | user, another_agent or system |
| turn.ended | background | object | yes | Work still running: a number each for subagents, commands and other |
| task.step_observed | step_ref | string | yes | The number of an item on the agent's own list, without its text |
| task.step_observed | status | string | yes | added or completed |
| tool.requested | tool_name | string | yes | The platform's own name |
| tool.requested | tool_kind | string | yes | read, write, execute, network, delegate, message, ask_user or other |
| tool.requested | targets | array | yes | Files or hosts named in the request. May be empty. |
| tool.requested | input_digest | string | yes | A keyed fingerprint of the whole input |
| tool.requested | summary | string | yes | One short line for people. At the basic level it is built only from fixed words and project paths. |
| tool.requested | effects | array | yes | Any of deletes, overwrites, publishes, by fixed rules in the connector |
| tool.requested | check_kind | string | null | test, build, lint or typecheck when recognised |
| tool.requested | rule_hits | array | yes | Identifiers of profile rules that matched. Never the text that matched. May be empty. |
| tool.requested | message_to_agent_id | string | null | The receiving student, matched by the connector. The name itself is not sent. |
| tool.requested | time_limit_ms | integer | null | The tool's own limit, if stated |
| tool.succeeded | exit_code | integer | null | For commands, when reported |
| tool.succeeded | result_digest | string | null | A keyed fingerprint of the result, with times and durations taken out first |
| tool.succeeded | changed_files | array | yes | Files the platform says were changed. May be empty. |
| tool.succeeded | duration_ms | integer | null | Where reported |
| tool.failed | exit_code | integer | null | For commands, when reported |
| tool.failed | error_kind | string | yes | exit_code, time_limit, not_found, access or other |
| tool.failed | error_line | string | null | Details. The first line, redacted. |
| tool.failed | result_digest | string | null | As above, for the error |
| tool.failed | duration_ms | integer | null | Where reported |
| tool.refused | refused_by | string | yes | puppet_master, platform, user or unknown |
| tool.closed | outcome | string | yes | detached, cancelled or unknown. Never a success. |
| approval.requested | request_id | string | yes | Made by the connector |
| approval.requested | kind | string | yes | permission, question, plan_approval, form or other |
| approval.requested | summary | string | yes | Built like the summary of tool.requested. The question itself is not sent. |
| approval.resolved | request_id | string | yes | |
| approval.resolved | resolution | string | yes | approved, denied, answered, cancelled or unknown |
| hold.engaged | ends_at | string | yes | When the hold will lapse unless resumed |
| hold.ended | reason | string | yes | resumed, lapsed, turn_ended or connector_restarted |
| subagent.started | subagent_kind | string | yes | The type of helper |
| subagent.ended | subagent_kind | string | yes | The type of helper |
| context.compacted | trigger | string | yes | manual or automatic |
| usage.reported | input_tokens | integer | yes | For one request to the model |
| usage.reported | output_tokens | integer | yes | For one request to the model |
| usage.reported | cache_read_tokens | integer | null | Where reported |
| usage.reported | cache_write_tokens | integer | null | Where reported |
| usage.reported | cost_usd | number | null | The platform's own estimate. Never a bill. |
| usage.reported | model | string | null | Where reported |
| instructions.supplied | command_ids | array | yes | Saved instructions or feedback were given to a later session, with the user's consent. Not used until Q-B07 is decided. |
| command.acknowledged | - | - | - | See document 06 for this one and the two below |
| command.handed_over | route | string | yes | |
| command.finished | status | string | yes | succeeded, failed, unsupported or timed_out |
| command.finished | reason | string | null | |
| command.finished | confirmed_by | string | yes | platform or connector |

An entry in targets or changed_files has path and outside. Path is relative to the project. For a file outside the project, outside is true and path is null, or at the details level the last part of the name. A network target has host instead of path.

Fingerprints use a secret that stays on the user's computer. They show that two inputs are equal without revealing them. No event carries a prompt, a reply, file contents or command output.

Token use may be missing. It comes from telemetry, which the installer adds only with the user's consent and never in place of settings that already exist. Without it no usage.reported is sent, and reports.usage is false. Missing use is unknown, and must never be stored, added up or shown as zero.

### Where they come from on Claude Code

| Claude Code signal | Event | Note |
|---|---|---|
| SessionStart: startup, resume, clear, fork | session.started | agent_id is kept across resume and clear. A fork gets a new one. SessionStart takes a command hook, not an HTTP hook (S1). |
| SessionStart: compact | context.compacted | Not a new session. Treating it as one would make a working agent idle in the middle of a turn. |
| UserPromptSubmit | turn.started | Also fires when Claude Code starts a turn itself (S1, D1). turn_id is prompt_id. |
| PreToolUse | tool.requested | Runs before the permission prompt, so nothing has started yet |
| PreToolUse for AskUserQuestion or ExitPlanMode | tool.requested, then approval.requested | The question is itself a tool call |
| PermissionRequest | approval.requested | Only reported in the first release. The user answers in the terminal. Has no tool_use_id. It is matched to the open call with the same tool, input and helper. If two match, tool_call_id is left out. |
| PostToolUse | tool.succeeded | A command or helper sent to the background gives tool.closed: detached |
| PostToolUseFailure | tool.failed | The exit code is on the first line of the error |
| PermissionDenied | tool.refused | Only in auto mode |
| PostToolBatch | tool.refused or tool.closed for each call still open | After a refused permission this was the only hook that followed (D1). The connector fills in what is missing, marked inferred. |
| Elicitation, ElicitationResult | approval.requested, approval.resolved | An MCP server asks the user |
| Stop | turn.ended: completed | Can fire more than once in a session (D1). background_tasks fills the background field. |
| StopFailure | turn.ended: failed | |
| Our own refusal with continue set to false, used only for cancel | turn.ended: cancelled | No Stop hook follows (W), so the connector sends this itself, with the mechanism connector |
| Interrupt | turn.ended: interrupted | Seen in W. Needs version 2.1.335. Does not fire while Claude Code is exiting, or when queued messages interrupt the turn. |
| SubagentStart, SubagentStop | subagent.started, subagent.ended | A stop without a known start is ignored, because internal helpers also fire it |
| TaskCreated, TaskCompleted | task.step_observed | Items on the agent's own list, only where the task tools are available |
| SessionEnd | session.ended | Limited to 1.5 seconds by default, so it will sometimes be lost. If the user runs claude stop, this is the confirmation. |
| Telemetry: api_request | usage.reported | Tokens and an estimated cost for each request (S2). In W the total matched the session's own result. Hooks do not report the usage of a turn. |
| Telemetry: tool_decision | approval.resolved | Exported every 5 seconds by default (S2) |
| claude agents --json | agent.checked | process comes from being listed with a process number, activity from status. It says busy during a hold. The field state is not used, because it still read done after a stop (D1, W). |

Notification is not used. Its permission and idle types arrive about 6 and 60 seconds late, and in a terminal they wait until the user stops typing. MessageDisplay is not used, because it carries the agent's text. The remaining hooks do not affect a state or a signal.

### Other platforms

The reports field in agent.registered says what each agent can show. A missing item weakens the states as sections 3 and 4 describe, and nothing else changes. For Codex, D1 saw a status of active or idle on threads that our own process started, which maps to turn.started and turn.ended, and the documentation has a flag for waiting on approval. For ChatGPT, only calls to our own tools can be seen, so idle, working, crashed and ended have no signal, and such a student would be unknown nearly all the time. Our advice is not to offer it as a connected agent. Document 02 decides.

## 7. Late, twice, out of order, or never

Late. The backend confirms the highest sequence it has stored, and the connector keeps everything after it. On reconnecting, the backend reads up to last_sequence while showing unknown with catching_up. The connector then checks each open session once, and the backend publishes one update with the present state. Old events go to the timeline marked as replayed, and produce no moments. A tool result that arrives after its turn ended completes the timeline and changes no state. A tool.requested with a new tool_call_id after turn.ended, without a subagent_id, reopens the turn, because the agent did carry on.

Twice. An event whose event_id or sequence is already stored is dropped. The same hook can also be reported twice if it is installed in two settings files, so the connector drops a second report with the same session, signal and tool call, and a second UserPromptSubmit with the same prompt_id.

Out of order. Events are applied in the order of sequence. If a number is skipped, the backend asks for it again and waits up to 5 seconds before applying the later ones. The final state is then the same as if everything had come in order. If tool.succeeded has a lower sequence than its tool.requested, which parallel hooks allow, both are kept and joined, and the call is never shown as open.

Missing. If the missing event does not come, the connector sends events.lost in its place, or the backend gives up after the 5 seconds. Later events still apply. The agent view has possibly_incomplete set to true until the next session.started, session.ended, turn.started, turn.ended or agent.checked, and the connector runs a check at once.

Invalid. A malformed event is rejected with a reason that does not repeat its content, and later events are accepted. The rejection also confirms its sequence, so that it is not sent for ever, and the agent it names is marked possibly_incomplete. An event for an agent_id that was never registered is rejected, and no agent is created. An impossible sequence, such as a tool finishing after its session ended, is stored, flagged and changes no state.

Never. Everything that opens has a fallback.

| Opened by | Closed by | If that never arrives |
|---|---|---|
| tool.requested | tool.succeeded, tool.failed, tool.refused, tool.closed | The end of the batch or the turn closes it as unknown. A cancelled tool sends nothing (S1). |
| approval.requested | approval.resolved | The end of its tool call or turn, or a check that says busy or idle |
| turn.started | turn.ended | The next turn.started, session.ended, or a check that says idle, closes it as unknown |
| subagent.started | subagent.ended | The next turn.ended carries the true number. session.ended clears all. |
| session.started | session.ended | A check that finds the process gone |
| hold.engaged | hold.ended | The end of the turn or session. If the connector is silent, the state is unknown. |
| connector.connected | connector.disconnected | Missed heartbeats |

A check can be overtaken by events. If the connector already holds a newer event from that session than as_of_sequence, it throws the check away.

If events come faster than they can be stored, the backend slows the connector down by not confirming them. The connector queues, and if its queue is full it drops the oldest and says so with events.lost. Nothing is lost silently.

## 8. Derived updates to the browser

Every message has schema_version, type, rev, sent_at, synthetic and payload. Rev rises by 1. If the browser sees a jump it asks for a new snapshot.

| Type | Payload | When |
|---|---|---|
| classroom.snapshot | agents, commands, signals, fresh_for_ms | On connecting, and on request |
| agent.state_changed | One whole agent view | Anything about the agent changed |
| agent.removed | agent_id | The user removed it |
| signal.raised, signal.cleared | One whole signal, in document 07 | Raised or changed, and cleared |
| task.finished | task_id, agent_id, basis, at | Once, live only |
| moment.observed | moment_id, kind, agent_id, other_agent_id, at | Once, live only |
| command.updated | One whole command view, in document 06 | Any step of a command |
| feedback.effect_observed | See document 06 | When we can tell whether a correction was acted on |
| instructions.supplied | command_ids, agent_id, session_id, at | Saved instructions or feedback reached a later session |
| timeline.added | agent_id, replayed, entries | For the panel |
| ping | Empty | Every 5 seconds |

| Field of the agent view | Type | Meaning |
|---|---|---|
| agent_id, session_id, name, platform | string | Which agent this is |
| state | string | One of the eight |
| previous_state | string or null | For the transition |
| reason | string | A code that explains the state |
| last_known_state | string or null | Only when the state is unknown |
| also | array of string | Other states whose conditions are also true |
| possibly_incomplete | boolean | Some events were lost |
| since | UTC time | When this state began |
| last_evidence_at | UTC time | The last real signal from the agent |
| evidence | string | observed or inferred |
| caused_by | UUID or null | The event behind the change. Null when a clock caused it. |
| pause | string | none, requested or holding. Requested means that nothing has been caught yet. |
| hold_ends_at | UTC time or null | When the hold will lapse |
| helpers_running | integer | |
| waiting_for | object or null | kind and summary of the oldest open request |
| task | object or null | task_id, title, blocked_by, steps_done and steps_known of the current task |
| capabilities | object | For each command: level (supported, partial or unsupported) and why, a sentence for the user |

The reasons are: session_open, turn_finished, interrupted, cancelled, missed_end, waiting_dependency (idle); turn_running, helpers_running (working); permission, question, plan_approval, form, other (waiting); hold (held); the error_kind values of turn.ended (failed); closed, closed_mid_work, process_closed (ended); process_gone (crashed); and the five in section 1 (unknown).

| Field of a timeline entry | Type | Meaning |
|---|---|---|
| entry_id | UUID | The event or command behind the entry |
| at | UTC time | When it happened |
| agent_id, session_id | string | Session_id is null when the entry belongs to no session |
| kind | string | The event type, command type or signal it comes from |
| by | string | agent, user or system |
| summary | string, up to 200 characters | One plain sentence that can be read aloud |

Every entry has a summary, including what the user did, such as feedback, a pause or a cancel. The backend builds it from fixed sentences and the facts of the event. No model writes it, so it cannot claim more than the event shows. For a command it says how far the command came, and never calls it done before it has succeeded.

All text in an update is untrusted, summaries included. The interface shows it as plain text.

## 9. Synthetic data and test mode

A mark in an event is a claim by its sender, so it cannot be what keeps test data apart. The credential does that. A connector is created as real or synthetic, and this never changes.

- On a synthetic connector's credential, every event must have synthetic true. On a real one, every event must have synthetic false. Anything else is rejected, so a mistake on either side is loud.
- A synthetic connector belongs to its own tenant with its own classroom. The ordinary separation between tenants keeps its events, baselines, feedback and commands away from real ones, and no second mechanism is needed.
- Every update from it carries synthetic true, so that the interface can always label it. The sample classroom for new users works the same way.
- Detectors do not receive synthetic, synthetic_run_id or the agent's name, because these could give away the answer. Scenario names and labels never enter the backend.
- Test mode is off by default, is turned on in the backend's own settings, and in the first release accepts connections only from the same computer. When it is off, a synthetic credential is refused.

Test mode uses the real clock. Faster tests should replace the clock inside the backend's own automated tests. It must not be possible to change the clock over the network.

## 10. Examples to test against

All of this is synthetic. First, raw events as they arrive at the backend, at the basic level of consent.

```json
[
  {"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000000","type":"connector.connected","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","occurred_at":"2027-01-05T09:00:00.000Z","time_source":"connector","evidence":"observed","source":{"mechanism":"connector","name":"connected"},"synthetic":true,"synthetic_run_id":"r-01","payload":{"connector_version":"0.1.0","first_sequence":1,"last_sequence":0}},
  {"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000001","type":"agent.registered","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":1,"occurred_at":"2027-01-05T09:00:02.000Z","time_source":"connector","evidence":"observed","source":{"mechanism":"connector","name":"register"},"synthetic":true,"synthetic_run_id":"r-01","agent_id":"a9e10000-0000-4000-8000-000000000001","platform":"claude_code","payload":{"name":"SIM sample-shop","project_ref":"k1:77ab","reports":{"approvals":true,"usage":true,"helpers":true,"checks":true,"steps":false,"wake":false}}},
  {"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000002","type":"session.started","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":2,"occurred_at":"2027-01-05T09:00:02.100Z","time_source":"connector","evidence":"observed","source":{"mechanism":"hook","name":"SessionStart"},"synthetic":true,"synthetic_run_id":"r-01","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","platform":"claude_code","payload":{"start_kind":"new","title":null,"model":null,"previous_session_id":null}},
  {"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000003","type":"turn.started","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":3,"occurred_at":"2027-01-05T09:00:10.000Z","time_source":"connector","evidence":"observed","source":{"mechanism":"hook","name":"UserPromptSubmit"},"synthetic":true,"synthetic_run_id":"r-01","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","turn_id":"t-1","platform":"claude_code","payload":{"trigger":"prompt"}},
  {"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000004","type":"tool.requested","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":4,"occurred_at":"2027-01-05T09:00:14.300Z","time_source":"connector","evidence":"observed","source":{"mechanism":"hook","name":"PreToolUse"},"synthetic":true,"synthetic_run_id":"r-01","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","turn_id":"t-1","tool_call_id":"c-1","platform":"claude_code","payload":{"tool_name":"Bash","tool_kind":"execute","targets":[],"input_digest":"k1:91fe","summary":"git push","effects":["publishes"],"check_kind":null,"rule_hits":[],"message_to_agent_id":null,"time_limit_ms":120000}},
  {"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000005","type":"approval.requested","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":5,"occurred_at":"2027-01-05T09:00:14.400Z","time_source":"connector","evidence":"observed","source":{"mechanism":"hook","name":"PermissionRequest"},"synthetic":true,"synthetic_run_id":"r-01","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","turn_id":"t-1","tool_call_id":"c-1","platform":"claude_code","caused_by":"0b6f0a51-0000-4000-8000-000000000004","payload":{"request_id":"q-1","kind":"permission","summary":"git push"}},
  {"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000006","type":"approval.resolved","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":6,"occurred_at":"2027-01-05T09:00:31.000Z","time_source":"platform","evidence":"observed","source":{"mechanism":"telemetry","name":"tool_decision"},"synthetic":true,"synthetic_run_id":"r-01","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","turn_id":"t-1","tool_call_id":"c-1","platform":"claude_code","payload":{"request_id":"q-1","resolution":"approved"}},
  {"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000007","type":"tool.succeeded","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":7,"occurred_at":"2027-01-05T09:00:31.900Z","time_source":"connector","evidence":"observed","source":{"mechanism":"hook","name":"PostToolUse"},"synthetic":true,"synthetic_run_id":"r-01","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","turn_id":"t-1","tool_call_id":"c-1","platform":"claude_code","payload":{"exit_code":0,"result_digest":"k1:e3b0","changed_files":[],"duration_ms":610}},
  {"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000008","type":"usage.reported","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":8,"occurred_at":"2027-01-05T09:00:33.000Z","time_source":"platform","evidence":"observed","source":{"mechanism":"telemetry","name":"api_request"},"synthetic":true,"synthetic_run_id":"r-01","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","turn_id":"t-1","platform":"claude_code","payload":{"input_tokens":1200,"output_tokens":180,"cache_read_tokens":9000,"cache_write_tokens":null,"cost_usd":0.01,"model":null}},
  {"schema_version":"1.0","event_id":"0b6f0a51-0000-4000-8000-000000000009","type":"turn.ended","stream_id":"5c1d7e90-0000-4000-8000-00000000000a","sequence":9,"occurred_at":"2027-01-05T09:00:36.000Z","time_source":"connector","evidence":"observed","source":{"mechanism":"hook","name":"Stop"},"synthetic":true,"synthetic_run_id":"r-01","agent_id":"a9e10000-0000-4000-8000-000000000001","session_id":"s-1","turn_id":"t-1","platform":"claude_code","payload":{"outcome":"completed","error_kind":null,"interrupted_by":null,"background":{"subagents":0,"commands":0,"other":0}}}
]
```

This is what the browser receives when the permission prompt opens, and later when an assigned task passes its check. The capabilities follow document 02, with waking switched off, which is the default.

```json
[
  {
    "schema_version": "1.0", "type": "agent.state_changed", "rev": 42, "sent_at": "2027-01-05T09:00:14.450Z", "synthetic": true,
    "payload": {
      "agent_id": "a9e10000-0000-4000-8000-000000000001", "session_id": "s-1", "name": "SIM sample-shop", "platform": "claude_code",
      "state": "waiting", "previous_state": "working", "reason": "permission", "last_known_state": null, "also": ["working"],
      "possibly_incomplete": false, "since": "2027-01-05T09:00:14.400Z", "last_evidence_at": "2027-01-05T09:00:14.400Z",
      "evidence": "observed", "caused_by": "0b6f0a51-0000-4000-8000-000000000005",
      "pause": "none", "hold_ends_at": null, "helpers_running": 0,
      "waiting_for": {"kind": "permission", "summary": "git push"},
      "task": null,
      "capabilities": {
        "feedback.corrective": {"level": "supported", "why": "Reaches the agent after its next tool call."},
        "feedback.positive": {"level": "supported", "why": "Saved to its record."},
        "task.assign": {"level": "partial", "why": "Starts when a turn ends. Waking an idle agent is switched off."},
        "message.send": {"level": "partial", "why": "Arrives after the next tool call. Waking an idle agent is switched off."},
        "pause": {"level": "partial", "why": "Holds the next tool call. It cannot stop a reply or a command that is already running."},
        "resume": {"level": "supported", "why": "Lets the held call run."},
        "disconnect": {"level": "supported", "why": "Stops sharing. The agent keeps running."},
        "cancel": {"level": "partial", "why": "Ends the turn at the next tool call. The session stays open."}
      }
    }
  },
  {
    "schema_version": "1.0", "type": "task.finished", "rev": 57, "sent_at": "2027-01-05T09:05:00.100Z", "synthetic": true,
    "payload": {"task_id": "3d5a0000-0000-4000-8000-000000000001", "agent_id": "a9e10000-0000-4000-8000-000000000001", "basis": "check_passed", "at": "2027-01-05T09:05:00.000Z"}
  }
]
```

The scenarios below test the state rules. Each step gives a time in seconds, the parts of an event that matter, and the state and reason expected straight afterwards. A step with clock true means that only time has passed. Heartbeats are assumed unless a step changes the link. The field checks says whether the platform supports a check.

```json
[
  {"name":"ordinary turn, with one failed tool","checks":true,"steps":[
    {"at":0,"type":"session.started","payload":{"start_kind":"new"},"expect":["idle","session_open"]},
    {"at":5,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":6,"type":"tool.requested","tool_call_id":"c1","payload":{},"expect":["working","turn_running"]},
    {"at":8,"type":"tool.failed","tool_call_id":"c1","payload":{},"expect":["working","turn_running"]},
    {"at":9,"type":"turn.ended","payload":{"outcome":"completed","background":{"subagents":0}},"expect":["idle","turn_finished"]},
    {"at":10,"type":"session.ended","payload":{"reason":"user_exit"},"expect":["ended","closed"]}]},
  {"name":"approval while a parallel call finishes","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":1,"type":"tool.requested","tool_call_id":"c1","payload":{},"expect":["working","turn_running"]},
    {"at":1,"type":"tool.requested","tool_call_id":"c2","payload":{},"expect":["working","turn_running"]},
    {"at":2,"type":"approval.requested","tool_call_id":"c1","payload":{"request_id":"q1","kind":"permission"},"expect":["waiting","permission"],"also":["working"]},
    {"at":3,"type":"tool.succeeded","tool_call_id":"c2","payload":{},"expect":["waiting","permission"],"also":["working"]},
    {"at":9,"type":"approval.resolved","payload":{"request_id":"q1","resolution":"approved"},"expect":["working","turn_running"]}]},
  {"name":"refused permission is closed by inference","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":1,"type":"tool.requested","tool_call_id":"c1","payload":{},"expect":["working","turn_running"]},
    {"at":1,"type":"approval.requested","tool_call_id":"c1","payload":{"request_id":"q1","kind":"permission"},"expect":["waiting","permission"],"also":["working"]},
    {"at":4,"type":"tool.refused","tool_call_id":"c1","payload":{"refused_by":"unknown"},"expect":["working","turn_running"]}]},
  {"name":"helper outlives the turn, so stop comes twice","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":1,"type":"subagent.started","subagent_id":"h1","payload":{},"expect":["working","turn_running"]},
    {"at":3,"type":"turn.ended","payload":{"outcome":"completed","background":{"subagents":1}},"expect":["working","helpers_running"]},
    {"at":20,"type":"subagent.ended","subagent_id":"h1","payload":{},"expect":["idle","turn_finished"]},
    {"at":21,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":25,"type":"turn.ended","payload":{"outcome":"completed","background":{"subagents":0}},"expect":["idle","turn_finished"]}]},
  {"name":"killed in the middle of work","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":1,"type":"tool.requested","tool_call_id":"c1","payload":{},"expect":["working","turn_running"]},
    {"at":62,"type":"agent.checked","payload":{"process":"gone","activity":"unknown"},"expect":["crashed","process_gone"]},
    {"at":90,"type":"session.started","payload":{"start_kind":"resumed"},"expect":["idle","session_open"]}]},
  {"name":"terminal closed while idle, goodbye lost","checks":true,"steps":[
    {"at":0,"type":"session.started","payload":{"start_kind":"new"},"expect":["idle","session_open"]},
    {"at":61,"type":"agent.checked","payload":{"process":"gone","activity":"unknown"},"expect":["ended","process_closed"]}]},
  {"name":"long quiet command, confirmed by a check, then checks stop answering","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":60,"type":"agent.checked","payload":{"process":"alive","activity":"busy"},"expect":["working","turn_running"]},
    {"at":170,"clock":true,"expect":["working","turn_running"]},
    {"at":181,"clock":true,"expect":["unknown","agent_silent"],"last_known":"working"},
    {"at":200,"type":"tool.requested","tool_call_id":"c1","payload":{},"expect":["working","turn_running"]}]},
  {"name":"platform without checks goes quiet","checks":false,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":1,"type":"tool.requested","tool_call_id":"c1","payload":{"time_limit_ms":300000},"expect":["working","turn_running"]},
    {"at":200,"clock":true,"expect":["working","turn_running"]},
    {"at":362,"clock":true,"expect":["unknown","agent_silent"],"last_known":"working"}]},
  {"name":"missed end of turn","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":60,"type":"agent.checked","payload":{"process":"alive","activity":"idle"},"expect":["idle","missed_end"]}]},
  {"name":"connector lost and back","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":20,"link":"connector_silent","expect":["unknown","connector_silent"],"last_known":"working"},
    {"at":50,"link":"catching_up","expect":["unknown","catching_up"],"last_known":"working"},
    {"at":50,"type":"turn.ended","payload":{"outcome":"completed","background":{"subagents":0}},"expect":["unknown","catching_up"],"last_known":"working"},
    {"at":51,"link":"live","expect":["idle","turn_finished"]}]},
  {"name":"events lost while work was open","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":5,"type":"events.lost","payload":{"reason":"buffer_full","first_lost_sequence":2,"lost_count":12},"expect":["working","turn_running"],"possibly_incomplete":true},
    {"at":6,"type":"tool.succeeded","tool_call_id":"c0","payload":{},"expect":["working","turn_running"],"possibly_incomplete":true},
    {"at":7,"type":"agent.checked","payload":{"process":"alive","activity":"idle"},"expect":["idle","missed_end"]}]},
  {"name":"hold catches a call while another waits for approval","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":1,"type":"tool.requested","tool_call_id":"c1","payload":{},"expect":["working","turn_running"]},
    {"at":2,"type":"approval.requested","tool_call_id":"c1","payload":{"request_id":"q1","kind":"permission"},"expect":["waiting","permission"],"also":["working"]},
    {"at":3,"type":"hold.engaged","tool_call_id":"c2","payload":{},"expect":["held","hold"],"also":["waiting","working"]},
    {"at":400,"clock":true,"expect":["held","hold"],"also":["waiting","working"]},
    {"at":401,"type":"approval.resolved","payload":{"request_id":"q1","resolution":"denied"},"expect":["held","hold"],"also":["working"]},
    {"at":402,"type":"hold.ended","payload":{"reason":"resumed"},"expect":["working","turn_running"]}]},
  {"name":"a check during a hold proves only that the process is alive","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":1,"type":"hold.engaged","tool_call_id":"c1","payload":{},"expect":["held","hold"],"also":["working"]},
    {"at":61,"type":"agent.checked","payload":{"process":"alive","activity":"busy"},"expect":["held","hold"],"also":["working"]},
    {"at":62,"type":"agent.checked","payload":{"process":"gone","activity":"unknown"},"expect":["crashed","process_gone"]}]},
  {"name":"hold lapses, so only the waiting call is refused","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":1,"type":"tool.requested","tool_call_id":"c1","payload":{},"expect":["working","turn_running"]},
    {"at":1,"type":"hold.engaged","tool_call_id":"c1","payload":{},"expect":["held","hold"],"also":["working"]},
    {"at":541,"type":"hold.ended","payload":{"reason":"lapsed"},"expect":["working","turn_running"]},
    {"at":541,"type":"tool.refused","tool_call_id":"c1","payload":{"refused_by":"puppet_master"},"expect":["working","turn_running"]},
    {"at":543,"type":"tool.requested","tool_call_id":"c2","payload":{},"expect":["working","turn_running"]},
    {"at":560,"type":"turn.ended","payload":{"outcome":"completed","background":{"subagents":0}},"expect":["idle","turn_finished"]}]},
  {"name":"cancelled from the classroom","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":4,"type":"turn.ended","payload":{"outcome":"cancelled","background":{"subagents":0}},"expect":["idle","cancelled"]}]},
  {"name":"usage limit, then work continues and the session closes","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":4,"type":"turn.ended","payload":{"outcome":"failed","error_kind":"rate_limit","background":{"subagents":0}},"expect":["failed","rate_limit"]},
    {"at":30,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":33,"type":"session.ended","payload":{"reason":"other"},"expect":["ended","closed_mid_work"]}]},
  {"name":"compaction is not a new session, and a late tool result changes nothing","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":3,"type":"context.compacted","payload":{"trigger":"automatic"},"expect":["working","turn_running"]},
    {"at":5,"type":"turn.ended","payload":{"outcome":"interrupted","interrupted_by":"user","background":{"subagents":0}},"expect":["idle","interrupted"]},
    {"at":6,"type":"tool.succeeded","tool_call_id":"c1","payload":{},"expect":["idle","interrupted"]}]},
  {"name":"disconnected on purpose","checks":true,"steps":[
    {"at":0,"type":"turn.started","payload":{},"expect":["working","turn_running"]},
    {"at":3,"link":"disconnected","expect":["unknown","disconnected"],"last_known":"working"}]}
]
```

Last, what the backend answers on the link: a connection accepted, a gap, a confirmation and a rejection.

```json
[
  {"schema_version":"1.0","type":"connection.accepted","payload":{"confirmed_sequence":0,"heartbeat_ms":5000}},
  {"schema_version":"1.0","type":"events.resend","payload":{"from_sequence":6,"to_sequence":7}},
  {"schema_version":"1.0","type":"events.confirmed","payload":{"sequence":9}},
  {"schema_version":"1.0","type":"event.rejected","payload":{"event_id":"0b6f0a51-0000-4000-8000-00000000000a","sequence":10,"code":"unknown_field","field":"payload.prompt"}}
]
```

## 11. Answer to the simulator's provisional contract

### One list or two axes

Version 0.1 had two axes, connection and activity. Our single list says the same thing in a different shape, and either can be turned into the other without losing anything that matters.

| 0.1: connection and activity | 1.0: state | Note |
|---|---|---|
| online with idle, working, held or failed | The same name | |
| online with waiting_approval | waiting | The reason says what for |
| any, with waiting_dependency | idle, with the reason waiting_dependency | See the table below |
| unknown with any activity | unknown, with connector_silent, agent_silent or catching_up, and the activity in last_known_state | |
| disconnected after connector.disconnected | unknown, with the reason disconnected, and last_known_state | |
| disconnected with ended, after session.ended | ended | |
| No equivalent | crashed | Added |

We keep the single list because the brief shows one behaviour at a time, and the order in section 4 settles once which one wins. With two axes, every reader would need its own rule for combining them.

The state names in 0.2-provisional came from a work brief that has been withdrawn, and should not be used. In timeout is held, and finished is split into the state ended and the moment task.finished.

### The rest

| Part of the provisional contract | Position | Reason |
|---|---|---|
| Two streams, raw in and derived out | Accepted | It stops the connector from claiming a state, and stops tests from feeding the backend its own answers |
| Signals beside the state, invalid without evidence | Accepted | |
| Envelope fields and names, no tenant field, received_at | Accepted, with turn_id, subagent_id, stream_id, source, time_source and evidence added | Closing rules need the turn. The others say how far to trust the event. |
| sequence for each session | Changed to one for each connector stream | Registration and losses have no session. One number gives one place to resume, and reveals a loss at the end of the stream. A simulator can give each agent its own stream. |
| Any event or heartbeat ends unknown | Changed | A heartbeat proves only that the connector lives. agent.checked and a second clock were added. |
| tool.started | Renamed tool.requested | The hook fires before the permission prompt and before our hold. A refused or held call never started. |
| tool.succeeded, tool.failed, tool.refused | Accepted, with tool.closed added | Cancelled and background calls need an ending that nobody can mistake for success |
| approval.requested, approval.resolved | Accepted, with a kind | Questions and forms also wait for the user |
| Waiting on a dependency as a state | Changed to a reason for idle, with blocked_by | We hold the task back, so it is a fact about the task and not about the agent. Waiting asks the user for something, and here they have nothing to give. |
| task.assigned as a raw event | Rejected | The backend assigns tasks. The connector reports only the command. |
| task.finished as a raw event | Moved to the derived stream, with a basis | No platform reports it, and the provisional list of updates had no way to tell the browser |
| Finished as a lasting state (0.2) | Rejected, and 0.1's view accepted | It is a moment. See section 2. |
| A cancelled finish is never celebrated | Accepted | It produces no task.finished |
| A clean disconnect differs from silence | Accepted | Same state, different reason. See section 1. |
| task.step_observed | Accepted | It fits the agent's own task list on Claude Code |
| A pause can lapse | Accepted, with hold.engaged and hold.ended added | No raw event reported a lapse |
| After a lapse the agent works on (C04) | Accepted, with one addition: the waiting call is refused | Someone who pressed pause and walked away does not want that command to run by itself. Developer 2 decided that the turn goes on (D-B18). |
| A lower sequence never changes the state | Changed. Late events are applied in order. | It contradicts scenario F02. If turn.started arrives after a later event, the agent would stay idle while it works. |
| A gap marks the state as possibly incomplete, and later events apply | Accepted | |
| agent.state_changed, signal.raised, signal.cleared, command.updated, feedback.effect_observed | Accepted | |
| Updates to the browser | Added classroom.snapshot, ping, moment.observed, timeline.added and agent.removed | Reconnecting, silence and moments need them |
| A reply to a message as an event | Rejected for the first release | Document 10 does not allow replies to be collected at any level. See Talk in document 06. |
| No source for Claude Code token use | Corrected | The api_request telemetry event reports tokens and an estimated cost for each request (S2). It has not been tested. |
| gRPC from connector to backend (0.2) | Replaced by WebSocket | Developer 2 decided this for the first release |

## 12. Changing the contract

Adding an optional field, a reason, a moment or a type raises the minor number. Removing or renaming a field, changing a meaning, or adding a state raises the major number and needs both developers first.

The two directions treat surprises differently. The backend refuses event fields it does not know, because the field list is a privacy protection. It refuses a connection with a newer minor or an unknown major version, with a reason, so the backend is always upgraded before the connector. The browser ignores fields, types and moments it does not know, shows an unknown reason as plain text, and shows a student with a state it does not know as unknown.

## 13. Needed from Developer 1

These are requirements on the web client. How to meet them is Developer 1's choice.

- Tell all eight states apart, and tell the user the reason for unknown. Disconnected on purpose must not read as a fault.
- Never present last_known_state as the present.
- Decide browser_disconnected in the browser, from fresh_for_ms.
- Act on a moment or task.finished once, only when it arrives live and is less than 10 seconds old. Never act on one from a snapshot or from replayed timeline entries.
- Keep the three values of basis distinct.
- Never let anything decorative be mistaken for a state, signal or moment.
- Always label synthetic data, in a way that cannot be dismissed.
- Ask for a new snapshot when rev jumps, and follow section 12 for values it does not know.
- Tell a requested pause apart from a held call.
- Show missing token use as unknown, never as zero, and cost as an estimate.
- Say that approval requests are answered in the agent's own terminal.
- Treat all text as untrusted and show it as plain text.

## Assumptions

| ID | Label | Assumption |
|---|---|---|
| B-A-01 | assumed | Hooks run synchronously, so a call's PreToolUse reaches the connector before the tool runs. |
| B-A-02 | assumed | tool_decision is exported soon after the user answers, and not only when the tool ends. |
| B-A-03 | assumed | claude agents --json reports sessions open in a terminal with a status that agrees with the hooks. S3 documents it. D1 and W could test only print mode and background sessions. |
| B-A-04 | assumed | Running that check once a minute is affordable on a computer with 8 GB of memory. |
| B-A-05 | assumed | A session started by /clear can be matched to the one it replaces through its process number. |
| B-A-06 | verified in W | The check says busy while one of our hooks is holding a call. |
| B-A-07 | settled by W | When we end a turn from a hook, no hook reports the end, so the connector sends turn.ended. An interrupt during a hold does report it. |
| B-A-08 | assumed | The SendMessage tool's input names the receiver in a form that the connector can match to a session. S4 describes the tool but not its input. |

## Needs from other documents

| Document | What is assumed here | What breaks if it is wrong |
|---|---|---|
| 02 | Its marks become levels: full is supported, partly is partial | The capabilities field |
| 03, 04 | The connector receives hooks, telemetry and check results, and sends turn.ended when it ends a turn itself | An agent would stay working after we stopped it, and crashed could not be told from quiet |
| 04 | The connector's queue survives a restart, and it sends events.lost because it cannot know which hooks it missed while down | A wrong state after a restart |
| 08 | It covers all eight states and tells the reasons for unknown apart | A true state would be shown as something else |
| 09 | It was written from an earlier draft. seq is now sequence, run_id is session_id, data is payload, and one schema_version replaces the version of each type. A synthetic connector must belong to its own tenant. | Column names, and test mode |
| 10 | Redaction, fingerprints and consent levels work as it says. rule_hits and error_kind were added here from its text. | The list of allowed fields |

## Sources

All pages were read on 2027-01-01. S1: https://code.claude.com/docs/en/hooks.md. S2: https://code.claude.com/docs/en/monitoring-usage.md. S3: https://code.claude.com/docs/en/agent-view.md. S4: https://code.claude.com/docs/en/tools-reference.md. D1: docs/handoffs/game/20270101-integration-research.md on the branch game/phase-zero-setup, whose spikes ran on macOS with Claude Code 2.1.358. W: integrations/spikes/claude-code-windows/, run on Windows with Claude Code 2.1.337 and reported in document 03.
