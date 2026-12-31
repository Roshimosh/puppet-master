# Backend file ownership

Set by Developer 2 on 1 January 2027 (D-B10). It applies to this session and to every worker it starts. If a path is not listed here, its ownership is unclear, so nobody changes it until Developer 2 has answered.

## Backend writes here

| Path | Holds |
|---|---|
| services/ | The Python backend, its database migrations, its tests and its own configuration. Not created yet. |
| integrations/ | The connector, hooks, MCP servers and skills, and backend spikes in integrations/spikes/. |
| docs/plan/backend/ | Plans, decisions, status and the journal of the backend side |
| docs/handoffs/backend/ | Handoff notes of the backend side |
| docs/assessment/ 02 to 07, 09, 10 and 12 | Backend documents, as recorded by the game side in D-G06 |

Backend configuration and dependency files stay inside services/ or integrations/, so nothing has to be added to the top folder.

## Shared, changed only after agreement

| Path | Rule |
|---|---|
| docs/assessment/ 01, 11 and 14 | Backend drafts, and game reviews (D-G06) |
| contracts/ | Backend proposes in a handoff note. Nothing is written until Developer 2 approves and the game side has agreed. |
| AGENTS.md | Written by the backend side, but it guides everyone. Changed only when Developer 2 approves the exact text. |
| main | Each side merges its own tested work with --no-ff (D-B17, D-G12). A backend merge may change only backend files. In a conflict, a file belonging to another side keeps that side's version. |

## Never changed by the backend side

- web/ and site/
- spikes/, which holds Developer 1's prototypes
- docs/plan/ outside docs/plan/backend/
- docs/handoffs/game/ and docs/assessment/ 08 and 13
- docs/PROJECT_JOURNAL.md and .gitignore
- tools/simulator/ and docs/handoffs/simulator/
- docs/BRIEF.md, which is frozen for everyone
- the branches game/* and simulator/*

## What the web client needs

The backend side writes down endpoints, schemas, WebSocket events, example responses marked as samples, and requirements. It does not say how the scene, characters or animations should show them.

## Before every commit

1. Fetch, and read new notes from the other sides.
2. Look at git status, and stage files by name.
3. Compare the staged list with the first two tables above. Anything outside the first table stops the commit.
4. Read the staged changes.

## Check of earlier commits

Every backend commit up to 76b590a was compared with this list on 1 January 2027. No file written by Developer 1 or the simulator session was changed. Three files lie outside the first table: exact copies of docs/BRIEF.md and .gitignore, and AGENTS.md, which the backend side wrote and later extended with the simulator's folders at its request.
