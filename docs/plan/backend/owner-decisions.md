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

D-B07 to D-B09 are decisions on design. They are not the P0 approval, which has not been given.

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
| Q-B11 | When a hold reaches its time limit, should the waiting call be refused, or go ahead? A failure of our own program would still let the agent work. | Refuse it. |
| Q-B12 | Should waking an idle session be on by default? It uses a hook that also holds back the end of the user's own claude -p runs. | No, the user switches it on. |
| Q-B13 | May the installer add telemetry settings to the user's Claude Code settings, after asking, and never replacing existing ones? Without them there is no token use for sessions the user started. | Yes. |
| Q-B14 | If Claude Code's store for plugins cannot hold the hook token, may it be kept as plain text with the limited rights in document 10? | Yes, after the store has been tested. |
| Q-B15 | Do sessions started by Puppet Master itself wait for the second release? They can be stopped at once, but need the user's own API key. | Yes. |

## Rules learned from rejections

None yet.
