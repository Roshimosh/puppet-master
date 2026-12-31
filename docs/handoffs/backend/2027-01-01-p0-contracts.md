# Handoff: contracts, behaviour and product requirements

- Date and time, with time zone: 2027-01-01, 02:57 IST
- Developer role: Developer 2, phase zero worker B
- Branch and starting commit: begun on backend-phase-zero, finished with backend-b1-foundation checked out at 1374d49. The worker made no commit. The manager commits these files.
- Version tag, if one was made: none
- Reviewed: game/phase-zero-setup at ad885b1 and simulator/s0-planning at b87da15

## For Developer 1: what document 08 needs

The state list is in sections 1 to 3 of document 05. It replaces every earlier list.

1. There are eight states: idle, working, waiting, held, failed, ended, crashed and unknown. The name is failed, not error. In timeout is called held. Finished is not a state.
2. Finished is a moment, called task.finished, as document 08 assumed. It carries its basis: user_accepted, check_passed or agent_reported. The last is only the agent's own word. The end of a turn is not a finished task. A cancelled task sends no task.finished at all.
3. Unknown carries a reason and the last state we were sure of. Your note assumed that silence and a clean disconnect are the same until 05 says otherwise. They are the same state, but the reason disconnected needs no attention, while connector_silent and agent_silent do.
4. Loops, deviation, conflicts and exceptional work are signals on top of a state, and not states.
5. The browser itself must decide that it has lost the backend, from fresh_for_ms.
6. A pause is first requested and then holding. At its limit the call is refused, and the agent becomes idle with hold_lapsed.
7. There is no percentage of progress, and token use can be missing. Missing is not zero.
8. Approval requests are only reported. The user answers in the terminal.

Saved instructions (D-G14) are in document 06, section 4. Everything typed or spoken is saved first and then delivered where possible. Waking an idle agent is off by default, so an instruction to an idle agent usually waits until the user types in the terminal. Saved, sent, delivered and acted on are four separate facts. For most instructions, acted on is "cannot tell".

After a hit, please send one feedback.corrective with the revised instructions once the user has answered your talk box, and not two commands. A hit without any words, that also points to no signal, is saved but not sent, because there is nothing to say.

Each of 05, 06 and 07 has a short list titled "Needed from Developer 1". They are requirements, and how to meet them is your choice.

## Completed work

Documents 05, 06, 07 and 01. The contract is version 0.3-draft. Documents 05 and 06 are complete from the backend's side and wait for Developer 1's agreement, after which they become 1.0.

## Files created, modified or removed

Created docs/assessment/01-product-requirements.md, 05-event-schema-and-state-machine.md, 06-command-and-feedback-delivery.md, 07-behavioural-intelligence.md and this note. Nothing else was changed.

## Architectural decisions, and why

These are proposals until both developers approve them, except where Developer 2 has already decided.

- The backend picks the state from separate facts in a fixed order, so the browser never has to work one out.
- A heartbeat proves only that the connector is alive. A second clock watches the agent.
- One sequence for each connector stream, not for each session, so that a loss at the end is noticed.
- timed_out says whether the outcome is known. "Nothing happened" and "we do not know" are different answers.
- Six of the ten detections use rules, three use statistics and one uses both. None uses machine learning, because there are no marked examples to test a model against.

## API, event and schema changes

All of it is new. For the simulator, section 11 of document 05 and section 9 of document 06 say what was accepted, changed and rejected, with the reasons. The largest changes are tool.started to tool.requested, one sequence for each stream, task.finished as an update from the backend and not a raw event, hold.engaged and hold.ended, and late events applied in order. Section 10 of 05 and section 8 of 06 have scenarios that the simulator can use.

## Dependencies introduced or modified

None.

## Tests performed and their real results

Throwaway scripts in Node, which are not in the repository, checked the documents on 2027-01-01.

- All JSON examples in 05, 06 and 07 parse, and the examples have exactly the fields in their tables.
- 18 state scenarios with 77 steps gave the expected state and reason, and cover all eight states. 11 command scenarios with 35 steps gave the expected status, and cover all six.
- Document 01 has 87 requirements. Each has a priority, a test and a lead, and the listed items of sections 3 to 8 of the brief are all covered.
- The baselines in document 07 were tried on synthetic data only. The results are in that document.

These tests show that the documents agree with themselves. The scripts follow the author's own reading of the rules, so they do not show that a separate implementation would agree, or that real agents behave this way.

Not tested: anything with a real agent. The results used from real sessions are Developer 1's spike and the Windows spike in document 03.

## Known issues and pending work

- The confirmation of delivery through telemetry has not been tried (B-A-09). Without it the connector's next hook is the fallback.
- Holds longer than 90 seconds and waking in an ordinary terminal have not been tried.
- All time limits and thresholds are proposals.

## Requests for other backend documents

- 04: say that a command to a silent connector may end as timed_out with an unknown outcome.
- 09: rename seq to sequence, run_id to session_id, data to payload, and version to schema_version. Rename alerts to signals, or note that they are the same. Add handed_over_at, confirmed_by, outcome_known and late_result to commands, and method, rule_id, facts and other_agent_id to alerts. Let a task that waits for a dependency have a pending command without expires_at. Keep the text of message.send until the user deletes it, with the scope column that feedback has. Its state_facts column fits as it is.
- 10: add a rule for speech, as Developer 1 asked. Some browsers send sound to their maker for recognition. We suggest that it is off until the user has read this, and that the backend receives only text. Also add rule_hits, error_kind, project_ref and message_to_agent_id to the allowed fields, if they are missing.
- 11: its rows for B2 should name saved instructions.

## Expected impact on the other developer

See the first section. Document 08 can start now from sections 1 to 3 of document 05.

## Actions required from the other session manager

1. Review 05 and 06, and answer with agreement or changes. Building against them starts only after that.
2. Review 01, above all R-13, R-23 to R-33 and R-87, which are yours to define.
3. Simulator: revise the provisional contract against 05 and 06.

## Decisions for Developer 2

- Approve the contract once Developer 1 has answered.
- Whether instructions and feedback may be supplied to later sessions (Q-B07). We recommend a separate option that is off by default.
- Whether the agent's last reply may be collected with its own consent. Without it, Talk goes one way. We recommend leaving it out of the first release.
- Whether the refusal at the end of a hold should also end the turn, as documents 05 and 06 propose. The decision so far covers only the refusal.

## Upcoming work affecting shared parts

contracts/ will be written from documents 05 and 06 once both developers have agreed.
