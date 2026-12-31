# The contract between the connector, the backend and the web client

Version 1.0, 1 January 2027. The backend side writes these files, and the game side approves every change. Do not edit them by hand. They are made from the backend's code and from documents 05 and 06 in docs/assessment, which explain what everything means. To make them again, run `uv run python ../tools/write_contracts.py` in services/backend. A test fails if they are out of date.

| File | Holds |
|---|---|
| events.schema.json | Everything the connector may send to the backend |
| link-replies.schema.json | Everything the backend may send on that link, including command.send and command.withdraw |
| requests.schema.json | What the web client may ask: command.send, command.withdraw, command.mark_effect, task.accept and task.reopen |
| updates.schema.json | What the backend sends to the web client: agent.state_changed, agent.removed, task.finished, timeline.added, command.updated, request.rejected, feedback.effect_observed and ping |
| examples/state-scenarios.json | Steps with the state expected after each one |
| examples/command-messages.json and command-scenarios.json | The same for commands |
| examples/events.json, link-replies.json, updates.json | One example of each kind of message, all synthetic |

The schemas for signals, signal.mark, moments, classroom.get and classroom.snapshot are added when phases B3 and B4 build them. Until then documents 05 to 07 define them.

The files also set limits that the documents leave open: identifiers have 1 to 200 characters, other text up to 4,000, whole numbers stay below 2 to the power of 53, and optional fields of an event are left out and never null.

Both sides have accepted the rule that when a hold runs out, only the waiting call is refused and the turn goes on (D-B18, D-G19).
