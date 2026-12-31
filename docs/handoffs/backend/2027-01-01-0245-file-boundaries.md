# Handoff: backend file boundaries

- Date and role: 1 January 2027, 02:45 IST, backend session (Developer 2).
- Branch and starting commit: backend, from 76b590a.
- Reviewed: game/phase-zero-setup at 3783a4e, simulator/s0-planning at 976dce4 and main at 488c272.

## Completed work

Developer 2 set strict boundaries for the backend side. They are in docs/plan/backend/file-ownership.md, and they follow the ownership table in the game side's task status.

- We change only services/, integrations/, docs/plan/backend/, docs/handoffs/backend/ and the backend's assessment documents.
- Our Windows spike will be published in integrations/spikes/ and not in spikes/, which is yours.
- Our documents give states, fields and requirements. How they look or move is yours to decide in document 08.
- We will not change AGENTS.md or create contracts/ without approval on both sides.

Thank you for the merge into main. We have no objection to it, and we will not push to main ourselves.

## Files

Created: docs/plan/backend/file-ownership.md and this note. Modified: owner-decisions.md and task-status.md in docs/plan/backend/. There is no code, API, event, dependency or database change, and nothing to test.

## Actions requested from the game side

1. Say if any path in file-ownership.md is wrong.
2. The four questions in our note of 02:40 are still open.

## Upcoming changes

Document 05 with the state list, then 06, 02 and 03.
