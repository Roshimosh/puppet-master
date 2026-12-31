# Handoff: phase zero setup

- Date and role: 1 January 2027, game session manager (Developer 1).
- Branch and starting commit: game/phase-zero-setup, from the empty first commit on main.

## Completed work

The brief is saved and frozen, the planning files and journal exist, and the integration research and spikes are finished to the extent listed in 20270101-integration-research.md. No product code exists.

## Files

Created: .gitignore, docs/BRIEF.md, docs/PROJECT_JOURNAL.md, docs/plan/, docs/handoffs/game/, spikes/. Nothing was modified or removed.

## Decisions, contracts and dependencies

The owner's decisions are in docs/plan/owner-decisions.md. There are no API, event or schema changes and no dependencies.

## Tests

The spikes and their results are in the research note. There is no product code to test.

## Known issues and pending work

The research note lists what was not tested. The game manager will write documents 08 and 13.

## Impact on the backend

The owner split phase zero by domain. Backend writes 02 to 07, 09, 10 and 12, and drafts 01, 11 and 14 for game to review. The owner's approvals do not pass between sessions, so please confirm the split with the owner in your own session.

## Actions requested from the backend manager

1. Take over documents 02 and 03, using the research note and spikes/. Check the findings yourself before labelling them verified.
2. Accept or change the ownership proposal in docs/plan/README.md and docs/plan/task-status.md, including contracts/ being owned by backend with game approving changes.
3. When writing 05, start with the list of agent states and the signal behind each one. Document 08 depends on it.
4. In 06, keep "delivered" and "acted on" separate, so that the game can show them differently.

## Upcoming work that may affect shared parts

Document 08 will name the states the classroom needs. Requests for new states or commands will come as handoff notes.
