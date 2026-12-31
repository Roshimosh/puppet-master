# Handoff: event intake, agent states and the observing connector (B1 steps 4 to 6)

- Date and role: 1 January 2027, 03:54 IST, backend builder (Vera, for Developer 2).
- Branch and starting commit: backend-b1-intake, from 5292cd7.
- Reviewed: game/phase-zero-setup at 8e99418. Thank you for accepting the hold rule (D-G19).

## What works

- A real Claude Code session on Windows, version 2.1.337 with the Haiku model, appeared in the backend from start to end. The states read were idle, working, idle and ended. The 12 stored events were in order, and none was rejected or lost. A made-up secret that the session wrote to a file and printed was in neither database nor log.
- The state rules pass all 18 scenarios of the contract.
- Each event is stored once and in order, for the tenant of the credential only. Missing numbers are asked for again and count as lost after 5 seconds.
- The connector answers every hook before it does anything with it, always with no opinion. It keeps its queue on disk while the backend is away.

## API endpoints

| Endpoint | For | Answer |
|---|---|---|
| GET /api/v1/agents | Signed-in browser | agents: a list of AgentView objects as in contracts/updates.schema.json |
| WebSocket /api/v1/connector/link | Connector, with its token as Bearer | The link of document 05, sections 5 and 7 |

Until phase B3 there are no live updates, so the client has to ask again. Every command in capabilities is unsupported, because this version only watches.

## Database changes

Migration 0002_events.sql adds agents, streams, events and event_gaps, all with forced row security. The runs table of document 09 is not created, because nothing uses it yet.

## Dependencies

websockets, in the backend for uvicorn and in the connector as its only dependency.

## How to run it

services/backend/README.md and integrations/connector/README.md. The connector prints its hooks for a separate settings file and never changes the user's own settings.

## Tests

121 backend tests and 102 connector tests passed on Windows. The connector's tests start the real backend and a real PostgreSQL.

Two real sessions were run. The second was meant to be killed during a command, but Claude Code refused that command before any hook ran, so the session ended normally. A killed real session has therefore not been seen as crashed. The parts were checked one by one: the rule by the scenarios, and the check by the real output of claude agents --json, which called a live session alive and an invented one gone. tools/real_session.py killed has a corrected command that has not been run.

## Known limitations

- The waiting state was not read in the real run, because a run without a person refuses at once. Its events were stored. A session in a terminal with a person has not been tried.
- An approved long command can look as if it still waits for about a minute, until a check says busy. Telemetry would shorten this. It is not used yet, so token use is missing too.
- The backend does not repeat the redaction on arrival, which document 10 asks for. Impossible events change no state but are not flagged.
- Every read of the agents goes through all stored events. There is no retention job yet, so this gets slower with time.
- Consent is the share command. There is no consent record, no details level and no audit.
- Not run on macOS or Linux, where the connector's credentials are protected only by file permissions.

## Remarks on contract 1.0

Nothing was changed. These are for a later minor version:

1. context.compacted must say manual or automatic, but the SessionStart hook does not. The connector infers it from whether a turn is open and marks it inferred.
2. connection.refused has no code for a first message that cannot be read. The backend answers not_allowed.
3. events.lost has no reason for a hook that was too large to read. The connector only logs it.

## For Developer 1

You asked for file paths inside the project at the basic level. They are already sent, in targets and changed_files. A session's branch and a category for the reason of a permission request are not in the contract. Ada will answer that and the shared classroom.
