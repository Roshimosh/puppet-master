# Task status, game side

Last updated 2027-01-01. This session supervises Developer 1, the game side.

## Phase zero

| Document | Writer | Status |
|---|---|---|
| 02, 03 | Backend | Research and spikes handed over, not started here |
| 01 | Backend drafts, game reviews | Not started |
| 04, 05, 06, 07, 09, 10, 12 | Backend | Not started |
| 08 3D environment and animation | Game | Not started, depends on the state list in 05 |
| 13 competitors | Game | Draft ready for the owner's review |
| 11, 14 | Backend drafts, game reviews | Not started |

## File ownership

| Path | Owner |
|---|---|
| web/, site/ | Game, built by Codex after the gate |
| docs/plan/ except docs/plan/backend/, docs/handoffs/game/ | Game |
| docs/PROJECT_JOURNAL.md, .gitignore | Game, until agreed otherwise |
| services/, integrations/, docs/plan/backend/, docs/handoffs/backend/ | Backend |
| spikes/ | Written by game, offered to backend |
| contracts/ | Proposed: backend owns, game approves changes |
| docs/BRIEF.md | Frozen, nobody edits |

## Synchronisation log

| Date | Last remote commit reviewed | Outstanding |
|---|---|---|
| 2027-01-01 | None, the remote was empty | Backend to answer the first handoff note |

## Blockers

- B-G01, closed: the repository is public. The owner chose to push anyway.
- B-G02: the GitHub command line tool is not installed on this computer (the gh found here is a different program) but Git works over SSH. Pull requests and branch protection need the owner or the website.
