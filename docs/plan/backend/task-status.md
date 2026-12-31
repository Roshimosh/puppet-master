# Task status, backend side

Last updated 2027-01-01. This session supervises Developer 2, the backend.

Phase B1 is under way (D-B16). Steps 1 and 2 are built and tested. Step 3, the contract files, waits for Developer 1 to agree to documents 05 and 06.

| B1 step | Status |
|---|---|
| 1. Backend, own database, health check | Done |
| 2. Sign-in, connector credentials, tenant separation | Done |
| 3. Contract files and their tests | Waits for Developer 1's agreement |
| 4. Event intake and state rules | After step 3 |
| 5. Connector with hooks that only observe | After step 4 |
| 6. A real session from start to end | After step 5 |

## Documents

| Document | Worker | Status |
|---|---|---|
| 02, 03 integrations | A | Checked and accepted. Its corrections were made in 04 and 10. |
| 01, 05, 06, 07 requirements, contracts and behaviour | B | Checked and accepted. 05 and 06 wait for Developer 1's agreement. 01 waits for the game side's review. |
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

## Where work stopped

On 1 January 2027 at 03:08 IST the five-hour plan limit reached 70 percent, so every session was stopped. The limit resets at 04:00 IST.

| Work | Where it stands | Next step |
|---|---|---|
| Approval | D-B16 rests on the word "approved". The rule asks for the exact phrase, and the game side has asked for it. | Developer 2 types the exact phrase. No more code is written before that. |
| Contract | The game side agrees to 0.3-draft with five changes, in its note 20270101-contract-answer.md. It has not yet seen the change of 03:07 about holds that run out. | Answer the five changes, then write contracts/ as version 1.0 |
| Code | Steps 1 and 2 of B1 are finished, with 37 tests passing. They are already in main. | Step 3 |
| Restarted P0 sessions | Two of them committed small corrections on branches beginning claude/backend-p0-. Nobody has reviewed them. | Compare them with the present documents before taking anything |
