# Owner decisions, backend side

Decisions given to the backend session manager by Developer 2. Decisions given on the game side are in docs/plan/owner-decisions.md. Approvals do not pass between the two sessions.

## Decided

| ID | Date | Decision |
|---|---|---|
| D-B01 | 2027-01-01 | The session manager creates and manages its own workers, split by task type and running at the same time, so that no task waits for another. For this side it replaces the wave order for writing the assessment. |
| D-B02 | 2027-01-01 | The stack is Python for the backend, D3.js, PostgreSQL, Neo4j, Docker, LangGraph, scikit-learn, gRPC for data streaming, and Amplify for hosting. |
| D-B03 | 2027-01-01 | This session supervises Developer 2, the backend. Developer 1 has the game and interface. |
| D-B04 | 2027-01-01 | Every development push carries a handoff note, which also serves as the checkpoint for that version. |
| D-B05 | 2027-01-01 | Backend work is collected on a branch named backend, in the repository Developer 2 named. A sound plays on Developer 2's computer for each push to it. |
| D-B06 | 2027-01-01 | This session is also the backend architect and implementation engineer. Backend work follows phases B0 to B6, each with its own approval. Only B0 may be done now. |
| D-B07 | 2027-01-01 | The first release uses Python, FastAPI, PostgreSQL and WebSocket, with D3.js for charts if Developer 1 agrees. Neo4j, gRPC, Docker, LangGraph, scikit-learn and Amplify move to later phases, on the conditions in document 04. This narrows D-B02 for the first release. |
| D-B08 | 2027-01-01 | Authentication is built in B1. The command record and acknowledgement move from B3 to B2. Contract tests start in B1. |
| D-B09 | 2027-01-01 | Orchestration in the first release means assigning tasks and recording dependencies between them. Agents do not start other agents. |
| D-B10 | 2027-01-01 | Strict boundaries. The backend side changes only its own files, never Developer 1's, and shared files only after explicit approval. Unclear ownership means asking first. The paths are in file-ownership.md. |
| D-B11 | 2027-01-01 | When a hold reaches its time limit, the connector refuses the waiting call. If Puppet Master itself fails, the agent carries on. |
| D-B12 | 2027-01-01 | Waking an idle session is off by default. The user switches it on. |
| D-B13 | 2027-01-01 | The installer may add telemetry settings to Claude Code with the user's consent. It never replaces existing ones. |
| D-B14 | 2027-01-01 | The hook token may be stored as plain text with limited rights, only if a test shows that Claude Code's store for plugins cannot hold it. |
| D-B15 | 2027-01-01 | Sessions started by Puppet Master itself wait for the second release. |
| D-B16 | 2027-01-01 | P0 approval. Developer 2 was asked to approve the start of B1 on stated terms and answered "approved". The terms: steps 1 and 2 of B1 start at once, the needed Python libraries may be downloaded, and step 3 onwards waits until the contract has been checked and Developer 1 agrees. |
| D-B17 | 2027-01-01 | Every tested backend push is also merged into main, with --no-ff and never by force. Conflicts are checked each time. The backend side resolves them in its own files, and keeps the other side's version of files it does not own. |
| D-B18 | 2027-01-01 | When a hold runs out, only the waiting action is refused. The agent's turn is not ended. This completes D-B11. |
| D-B19 | 2027-01-01 | Developer 2 typed the exact phrase "APPROVED: P0" in the backend session at 03:09 IST. This confirms D-B16 and covers the code of B1 steps 1 and 2, which was written before it. |
| D-B20 | 2027-01-01 | The event and command contract is approved as version 1.0, with the five changes the game side asked for in 20270101-contract-answer.md. Shared classrooms across computers are a later feature. The rule on holds that run out (D-B18) is newer than the game side's agreement and is marked as unconfirmed until it answers. |
| D-B21 | 2027-01-01 | The P0 approval that Developer 2 gives in the manager's session also covers the sessions that this manager starts. Developer 2 approved the exact wording of the rule in AGENTS.md. |
| D-B22 | 2027-01-01 | Puppet Master is free, for friends who work on the same projects. Payments, plans and customer accounts are dropped. The order is B2, B3, then the shared classroom, each friend with their own key. How the computers of friends connect is decided at B3. |
| D-B23 | 2027-01-01 | Phase B1 is accepted and phase B2 may start. |
| D-B24 | 2027-01-01 | Answer to the game side's change of direction (D-G24). B2 goes on with pausing, messages, feedback and cancel. Tasks that depend on other tasks are on hold. The backend is then connected to the office on each computer. Sharing between friends begins with viewing only. |

## Open

| ID | Question | Recommendation |
|---|---|---|
| Q-B01 | Does Developer 2 confirm the split of the fourteen documents recorded by the game side as D-G06? Backend writes 02 to 07, 09, 10 and 12, and drafts 01, 11 and 14. Game writes 08 and 13. | Yes. D-B06 confirms the backend subjects. It does not mention drafting 01, 11 and 14, so that part is still open. |
| Q-B03 | Should the product keep its name? An active agent tool called Puppetmaster and a smaller one called Puppet Master already exist. | Choose a new name before publishing a product page. Evidence is in documents 13 and 14. |
| Q-B04 | May the Codex command line tool on this computer be updated from 0.77.0? | Yes, if a Windows check of Codex is wanted. |
| Q-B07 | Should feedback be supplied to later sessions? Anthropic's directory policy appears to forbid it for listed software. | Build it as a separate option, off by default, and ask Anthropic in writing before seeking a listing. |
| Q-B08 | Who pays for language model reviews in the first release? | The user, with their own key, and reviews are off by default. |
| Q-B09 | How long are events kept by default? | 30 days. |
| Q-B10 | A local release has no account to create, although the brief starts with one. Is that departure accepted? It also needs Developer 1. | Yes. |

## Rules learned from rejections

None yet.
