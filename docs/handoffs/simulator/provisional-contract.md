# Provisional event and command contract

Status: a proposal and an input to documents 05 and 06. It is not approved, and nobody should build against it outside tools/simulator/. Version: 0.1-provisional. The backend owns the final contract.

Evidence for platform behaviour comes from docs/handoffs/game/20270101-integration-research.md. The simulator session has not repeated those tests.

## Event envelope

| Field | Meaning |
|---|---|
| schema_version | For example 0.1-provisional |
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
| agent.state_changed | The state on both axes below, with the event that caused it |
| signal.raised, signal.cleared | Kind, detection method, evidence event identifiers, and severity |
| command.updated | Current status of a command |
| feedback.effect_observed | Whether a delivered correction was acted on: yes, no or unknown |

A signal without evidence identifiers is invalid.

## Agent state

One list of states cannot describe an agent that was working when its connection was lost, so the proposal has two axes and a set of signals.

| Connection | Entered when | Left when |
|---|---|---|
| online | Any event or heartbeat arrives | Heartbeats stop, or a clean disconnect |
| unknown | No heartbeat within the limit | A heartbeat, a clean disconnect or the session ending |
| disconnected | connector.disconnected or session.ended | A new connection |

| Activity | Entered when | Left when |
|---|---|---|
| idle | session.started, or turn.ended with no background work | turn.started |
| working | turn.started, or a tool event | Turn end, hold, approval or failure |
| waiting_approval | approval.requested | approval.resolved, tool.refused or turn end |
| waiting_dependency | An unfinished dependency is recorded on the task | The dependency finishes |
| held | The connector confirms that a pause is holding a call | Resume, or the hold lapses |
| failed | The turn ends in failure | A new turn |
| ended | session.ended | A new session |

While the connection is unknown, the last activity is kept and shown as "last seen", never as current.

A finished task is an event that the game may celebrate, not a lasting state. Looping, deviating, conflicting, duplicating and performing unusually well are signals, which can be active in any state.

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
| Timeout | pause | The connector confirms that it is holding a call |
| Resume | resume | The connector confirms the release |
| Dismiss | disconnect, or cancel | The connector closes, or the turn is confirmed ended |

Fields are command_id, type, agent_id, issued_at, expires_at and payload.

### Lifecycle

pending, then acknowledged, then running, then exactly one of succeeded, failed, unsupported or timed_out. A command can go from pending or acknowledged straight to any terminal status except succeeded.

- Terminal statuses are final. A late confirmation is recorded in the history and shown, but does not turn timed_out into succeeded.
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
