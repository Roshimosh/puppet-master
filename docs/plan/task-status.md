# Task status, game side

Last updated 2027-01-01. This session supervises Developer 1, the game side.

## Phase zero

| Document | Writer | Status |
|---|---|---|
| 02, 03 | Backend | Research handed over. Backend's worker A is writing them. |
| 01 | Backend drafts, game reviews | Backend's worker B is writing it |
| 04, 05, 06, 07, 09, 10, 12 | Backend | In progress on the backend side, none pushed yet |
| 08 3D environment and animation | Game | Not started, depends on the state list in 05 |
| 13 competitors | Game | Draft ready for the owner's review |
| Animation preview (spike) | Game | First version running locally, for the owner's comments |
| 11, 14 | Backend drafts, game reviews | 14 drafted on the backend side, not pushed; 11 waits |

## File ownership

| Path | Owner |
|---|---|
| web/, site/ | Game, built by Codex after the gate |
| docs/plan/ except docs/plan/backend/, docs/handoffs/game/ | Game |
| docs/PROJECT_JOURNAL.md, .gitignore | Game, until agreed otherwise |
| services/, integrations/, docs/plan/backend/, docs/handoffs/backend/ | Backend |
| spikes/ | Written by game, offered to backend |
| contracts/ | Proposed: backend owns, game approves changes |
| tools/simulator/, docs/handoffs/simulator/, branches simulator/* | Simulator session (as its notes record; the owner has not confirmed it here) |
| docs/BRIEF.md | Frozen, nobody edits |

## Synchronisation log

| Date | Last remote commit reviewed | Outstanding |
|---|---|---|
| 2027-01-01 | None, the remote was empty | Backend to answer the first handoff note |
| 2027-01-01 | backend 6b0b84c, backend-phase-zero fb3b900, simulator/s0-planning 976dce4 | Backend to settle the state list in 05, treat gRPC as an assumption until 04, and add the simulator to AGENTS.md |
| 2027-01-01 | backend 09d5a00, simulator 976dce4, game 0838347; all three merged into main as afbaec1 | Game to review 04, 09, 10, 12 and 14, and fold the backend's competitor evidence into 13 |

## Blockers

- B-G01, closed: the repository is public. The owner chose to push anyway.
- B-G03: the shared working folder. The simulator session works in its own worktree. Other sessions must not check out, stash or clean in this tree.
- B-G02: the GitHub command line tool is not installed on this computer (the gh found here is a different program) but Git works over SSH. Pull requests and branch protection need the owner or the website.
