# Task status, backend side

Last updated 2027-01-01. This session supervises Developer 2, the backend.

Phase B1 is under way (D-B16). All six steps are built and tested on backend-b1-intake. What is still missing is in the handoff note 2027-01-01-0354-b1-intake-connector.md. The killed session it lists as open is settled in 2027-01-01-0358-killed-session.md.

| B1 step | Status |
|---|---|
| 1. Backend, own database, health check | Done |
| 2. Sign-in, connector credentials, tenant separation | Done |
| 3. Contract files and their tests | Done |
| 4. Event intake and state rules | Done. 121 backend tests pass. |
| 5. Connector with hooks that only observe | Done on Windows. 102 connector tests pass. |
| 6. A real session from start to end | Done. A session that was killed showed as crashed after 59 seconds. |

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

## Now

| Work | Where it stands | Next step |
|---|---|---|
| B1 | Finished and in main, with 121 backend and 102 connector tests. | None |
| B2 | Built on backend-b2-commands, with 241 backend and 161 connector tests. Not in main. See 2027-01-01-0440-b2-commands.md. | Decide whether tasks stay in, because D-B24 put them on hold after they were ordered. Decide what to do about a real session that ignored a correction. |
| Restarted P0 sessions | Two of them committed small corrections on branches beginning claude/backend-p0-. Nobody has reviewed them. | Compare them with the present documents before taking anything |
| Contract 1.1 | Proposed in our note to the game side: the branch of a session, a reason for permission requests and more kinds of dangerous action. | The game side answers |
