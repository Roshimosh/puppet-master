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

## Open

| ID | Question | Recommendation |
|---|---|---|
| Q-B01 | Does Developer 2 confirm the split of the fourteen documents recorded by the game side as D-G06? Backend writes 02 to 07, 09, 10 and 12, and drafts 01, 11 and 14. Game writes 08 and 13. | Yes. Work is proceeding on this basis. |
| Q-B02 | D-B02 differs from the technologies named in section 7 of the brief. Which parts belong in the first release? | Decide from document 04, which compares them. |
| Q-B03 | Should the product keep its name? An active agent tool called Puppetmaster and a smaller one called Puppet Master already exist. | Choose a new name before publishing a product page. Evidence is in documents 13 and 14. |
| Q-B04 | May the Codex command line tool on this computer be updated from 0.77.0? | Yes, if a Windows check of Codex is wanted. |

## Rules learned from rejections

None yet.
