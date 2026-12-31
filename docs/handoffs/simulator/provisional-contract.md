# Provisional event and command contract

Correction, 1 January 2027: the backend withdrew the "fixed vocabulary" that version 0.2 follows (backend note 2027-01-01-0245-state-names-withdrawn.md). The seven state names, the command statuses and the reason values below are therefore not agreed, and nobody should use them, document 08 included. Document 05 will decide the states and document 06 the command statuses, and this contract will be revised after they are pushed. The backend also decided that the first release uses WebSocket and JSON on both links, not gRPC (backend note 2027-01-01-0240-stack-decided.md).

Status: a proposal and an input to documents 05 and 06. It is not approved, and nobody should build against it outside tools/simulator/. Version: 0.2-provisional. Version 0.2 uses the backend's fixed vocabulary from docs/plan/backend/briefs/p0-parallel.md. The backend owns the final contract.

Evidence for platform behaviour comes from docs/handoffs/game/20270101-integration-research.md. The simulator session has not repeated those tests.

## Event envelope

| Field | Meaning |
|---|---|
| schema_version | For example 0.2-provisional |
| event_id | Unique. Receivers use it to discard duplicates. |
| type | One of the types below |
| agent_id, session_id | An agent keeps its identifier across sessions |
| sequence | Increases by one per session at the sender. Reveals gaps and reordering. |
| occurred_at | Time at the sender, UTC |
| platform | claude_code, codex, grok_build, chatgpt or custom |
| task_id, tool_call_id, command_id, caused_by | Optional links to related records |
| synthetic | Always true from the simulator, with a run identifier that has no scenario meaning |
| payload | Fields for the type |

The receiver adds its own received_at. There is no tenant field, because identity comes only from the credential.

## Transport

The backend has chosen gRPC from connector to backend and WebSocket from backend to browser. The simulator will use gRPC in backend testing mode and WebSocket in game development mode, and needs the backend's service definitions before S4. The tables here describe content, not encoding.

## Raw events, from connector to backend

| Group | Types |
|---|---|
| Registration and session | agent.registered, session.started, session.ended |
| Connection | connector.connected, connector.disconnected, heartbeat |
| Turn and task | turn.started, turn.ended, task.assigned, task.step_observed, task.finished |
| Tools | tool.started, tool.succeeded, tool.failed, tool.refused |
| Approval | approval.requested, approval.resolved |
| Usage | usage.reported, only where the platform supplies it |
| Commands | command.acknowledged, command.started, command.finished |

connector.disconnected is sent only on a clean exit. A crash or a lost network produces nothing, and the receiver has to notice the missing heartbeats.

The research shows that some refused Claude Code calls have no closing event of their own. The connector may have to infer tool.refused, and the backend must tolerate a tool.started that never closes.

## Derived updates, from backend to game

| Type | Content |
|---|---|
| agent.state_changed | The state and reason below, with the event that caused it |
| signal.raised, signal.cleared | Kind, detection method, evidence event identifiers, and severity |
| command.updated | Current status of a command |
| feedback.effect_observed | Whether a delivered correction was acted on: yes, no or unknown |

A signal without evidence identifiers is invalid.

## Agent state

The backend's phase zero brief fixes seven state names, and the simulator uses them: idle, working, waiting, in timeout, failed, finished and unknown. Detail goes in a reason field, so the names stay fixed.

| State | Reason values | Entered when | Left when |
|---|---|---|---|
| idle | none | session.started, or turn.ended with no background work | turn.started |
| working | none | turn.started, or a tool event | Turn end, hold, approval or failure |
| waiting | approval, dependency | approval.requested, or an unfinished dependency is recorded on the task | approval.resolved, tool.refused, the dependency finishing, or turn end |
| in timeout | holding, lapsed | The connector confirms that a pause is holding a call | Resume, or the hold lapses |
| failed | none | The turn ends in failure | A new turn |
| finished | completed, cancelled, ended | task.finished, a confirmed cancel, or session.ended | turn.started or a new session |
| unknown | no_heartbeat, disconnected | No heartbeat within the limit, or connector.disconnected | Any event or heartbeat |

While the state is unknown, the last known state is kept as "last seen" and is never shown as current. The simulator proposes to document 05 that finished with the reason cancelled must never be celebrated, and that unknown with the reason disconnected (a clean exit) differs from silence.

Looping, deviating, conflicting, duplicating and performing unusually well are signals, which can be active in any state.

### Imperfect delivery

- A duplicate event_id is ignored.
- An event with a lower sequence than one already applied is stored in the history and does not change the current state.
- A gap in sequence marks the state as possibly incomplete. Later events still apply.
- An unknown major schema version is rejected with a reason. Unknown optional fields are ignored.

## Commands

| Interaction | Provisional command | Succeeds when |
|---|---|---|
| Spank | feedback.corrective | The connector confirms delivery into the agent's context |
| Praise, Kiss | feedback.positive with a gesture | The backend has stored it. Delivery to the agent is separate. |
| Assign homework | task.assign | The agent's turn for the task has started |
| Talk | message.send | The connector confirms delivery. A reply is a separate event. |
| Inspect | A read of stored data, not an agent command | The data is returned |
| Timeout | pause, shown as "in timeout" | The connector confirms that it is holding a call |
| Resume | resume | The connector confirms the release |
| Dismiss | disconnect, or cancel | The connector closes, or the turn is confirmed ended |

Fields are command_id, type, agent_id, issued_at, expires_at and payload.

### Lifecycle

pending, then acknowledged, then exactly one of succeeded, failed, unsupported or timed out, which are the backend's fixed command statuses. While the agent side is working on a command it stays acknowledged. A command can go from pending or acknowledged straight to any terminal status except succeeded.

- Terminal statuses are final. A late confirmation is recorded in the history and shown, but does not turn timed out into succeeded.
- The agent side must drop a command after expires_at, so that a pause reported as timed out does not take effect later.
- Sending the same command_id with the same content returns the existing status and does nothing twice. The same command_id with different content is rejected.
- Commands for one agent run in the order received. Resume and cancel may overtake a waiting pause.
- For corrections, "delivered" is the command's success, and "acted on" is reported separately.

## Platform profiles

A profile limits what a simulated agent can do. "Tested" means seen in the game manager's spikes and "documented" means read but not tested. The backend's document 02 will replace this table.

| Command | Claude Code | Codex, on a thread our app-server started | ChatGPT |
|---|---|---|---|
| feedback.corrective | After the next tool call, tested | Steering a running turn, tested | Unsupported, assumed |
| message.send, task.assign | An idle background session can be woken, tested. In a terminal, unknown. | New turn, tested | Unsupported, assumed |
| pause, resume | Holds before the next tool call, tested for about 20 seconds. Lapses at the hook limit, documented. | A 5 second hook hold was tested in codex exec, not on an app-server thread | Unsupported, assumed |
| cancel | Ends the turn at the next tool call, tested | Interrupts the turn, tested | Unsupported, assumed |
| Token use | No source listed | In hooks, tested | Unsupported, assumed |

A pause sent to an agent that makes no further tool calls stays pending and then times out. Storing feedback and disconnecting are our own operations and work for every platform. Grok Build has no profile yet, because nothing was tested. A custom profile supports everything and is meant for exercising the interface, not for representing a real product.
