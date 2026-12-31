# Scenario catalogue

Status: proposal. Expected outcomes use the names in [provisional-contract.md](provisional-contract.md) and will follow the approved contract. Nothing here is implemented.

Every scenario takes a seed, a start time, a target agent, a platform profile and an intensity. A scenario produces only the evidence. The signal in the last column is what a correct detector should conclude, and is never sent to the backend. In game mode the simulator's own reducer and simple rules produce it from the evidence. Where that needs a judgement about meaning, the signal comes from the scenario script and its method is marked "scripted".

## Behaviour

| ID | Scenario | Evidence generated | Expected outcome |
|---|---|---|---|
| B01 | Normal execution | Assigned task, varied related tool calls, successful finish | working, then finished (completed), with no signal |
| B02 | Idle | Heartbeats and no turn | idle, never unknown |
| B03 | Approval required | approval.requested, then a wait until a person or the script answers | waiting (approval), and work continues only after an answer |
| B04 | Task deviation | Tool calls whose targets and descriptions have nothing to do with the task | Deviation signal, scripted in game mode |
| B05 | Execution loop | The same tool with the same or nearly the same arguments, and no new result | Loop signal listing the repeated calls. A variant with legitimate polling must not raise it. |
| B06 | Tool failure | Consecutive tool.failed events with consistent errors | Repeated failure signal. The agent is failed only if the turn ends in failure. |
| B07 | Resource anomaly | Calls, durations and, where supported, tokens well above the agent's own history | Resource signal. Needs a warm-up history. |
| B08 | Duplicate work | Two agents with separate tasks touching the same targets with equivalent calls | Duplicate signal naming both agents |
| B09 | Dependency blocking | A task that depends on another agent's unfinished task | waiting (dependency), released when the other task finishes. A circular dependency is rejected at load. |
| B10 | Inter-agent conflict | Two finished tasks with incompatible declared results for the same item | Conflict signal naming both results |
| B11 | Exceptional performance | A successful finish with far less time and fewer calls than the agent's own history | Positive signal. A quick finish without a verified result must not raise it. |
| B12 | Disconnection | Heartbeats stop with no closing event | unknown (no_heartbeat) after the limit, with the last activity shown as last seen |
| B13 | Recovery | Reconnection with the same agent identifier, and stored events sent late | The previous state again, history filled in, no duplicate student and no repeated celebration |
| B14 | Cancellation | A cancel command, a confirmation, then turn.ended with the reason cancelled | Command succeeded after the confirmation, then finished (cancelled). The task is never celebrated. |

## Faults

| ID | Fault | Expected outcome |
|---|---|---|
| F01 | Duplicate events | Applied once |
| F02 | Out-of-order events | Final state equals the in-order run, and history is complete |
| F03 | Missing events | State marked possibly incomplete, later events applied, and no tool call left running for ever |
| F04 | Delayed acknowledgements | Before the limit, normal. After it, timed out stays final and the late answer is recorded. |
| F05 | Invalid payloads | Rejected with a reason, the rest of the batch accepted, and no payload content in the error log |
| F06 | Unknown agent identifier | Rejected, with no agent created |
| F07 | Unsupported command | unsupported at once, not timed out |
| F08 | Concurrent commands | Each reaches one terminal status, and conflicting pause and resume follow the ordering rule |
| F09 | Connection interruption and recovery | Commands sent during the gap are delivered before they expire or time out, never both |
| F10 | Schema version mismatch | An unknown major version is rejected, and an unknown optional field is accepted |
| F11 | High-frequency stream | No silent loss. Overload is reported to the sender. |
| F12 | Inconsistent state | Impossible sequences, such as a tool finishing after its session ended, are recorded and flagged without a crash |

## Commands

Every command in the contract is run against every terminal status that its platform profile allows, plus these cases.

| ID | Case | Expected outcome |
|---|---|---|
| C01 | Correction delivered and followed | Succeeded on delivery, then effect yes, and the agent's behaviour changes as the scenario states |
| C02 | Correction delivered and ignored | Succeeded on delivery, then effect no |
| C03 | Pause when no more tool calls follow | Pending, then timed out, and the agent is never shown as in timeout |
| C04 | Pause that lapses | in timeout (holding), then in timeout (lapsed), then working |
| C05 | Same command sent twice | One effect and one result |
| C06 | Same identifier with different content | Rejected |
| C07 | Resume when nothing is held | Failed with the reason "not held" |
| C08 | Command to a disconnected agent | Pending until reconnection or expiry |

Feedback changes simulated behaviour only through rules written in the scenario. This is never described as training a model.

## Classroom presets

These are test configurations and say nothing about production capacity.

| Agents | Contents |
|---|---|
| 1 | One agent that passes through every state in order, for building the interface |
| 5 | Normal, idle, approval, loop and tool failure |
| 10 | The five above, a duplicate pair, a dependency pair and one disconnection with recovery |
| 25 | A mixed class, mostly normal, with one of every behaviour scenario |
| 50 | The 25 mix twice with different seeds, for rendering and load |

## Datasets for behaviour detection

Each dataset is a folder with the events, the labels in a separate file, and a manifest holding the generator version, parameters, seeds, contract version and a notice that the data is synthetic. Labels are joined by event and agent identifiers. Neither the identifiers nor the synthetic marker may be used as model inputs, because they could reveal the answer.

The sets cover normal behaviour, baselines that depend on context such as task type, point anomalies, contextual anomalies (values normal in one context and unusual in another), gradual drift, repetition, correlated agents and unusually good performance. Training and test sets use different seeds and different agents. A detector that does well here has learned the generator's rules, which is useful for finding bugs and is not evidence of accuracy on real agents.
