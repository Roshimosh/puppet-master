# Task status, backend side

Last updated 2027-01-01. This session supervises Developer 2, the backend.

Phase B0 is under way, which is the backend half of phase zero. The assessment is in b0-assessment.md and waits for approval. Four background workers write the documents at the same time, and the manager checks each one before it is committed. No product code may be written.

## Documents

| Document | Worker | Status |
|---|---|---|
| 02, 03 integrations | A | Checked and accepted. Its corrections were made in 04 and 10. |
| 01, 05, 06, 07 requirements, contracts and behaviour | B | In progress. The state list in 05 comes first, because 08 needs it. |
| 04, 09, 10, 12 architecture, data, security and cost | C | Checked and accepted. They still have to be reconciled with 01 to 03, 06 and 07. |
| 14 risks | D | Checked and accepted after one correction round |
| 11 roadmap | Manager | Drafted. Waits for review by the game side and for the last documents. |
| 08, 13 | Developer 1 | See docs/plan/task-status.md |

## Synchronisation log

| Date | Last game commit reviewed | Outstanding |
|---|---|---|
| 2027-01-01 | 36783a5 on game/phase-zero-setup | Game to answer the note of 02:35 |
| 2027-01-01 | 976dce4 on simulator/s0-planning | Backend to answer the contract through documents 05 and 06 |
| 2027-01-01 | 0838347 on game/phase-zero-setup | Game to say whether it agrees to D3.js. Backend to publish the state list in 05. |
| 2027-01-01 | 3783a4e on game/phase-zero-setup, main at 488c272 | Game to review 04, 09, 10, 12 and 14. Backend to publish 05. |

## Blockers

| ID | Blocker | Needs |
|---|---|---|
| B-B01 | The GitHub command line tool is signed out, so pull requests and branch protection cannot be set up from here | Developer 2 signs in, or uses the website |

## Usage

All sessions stop at 70 percent of whichever plan limit gets there first.
