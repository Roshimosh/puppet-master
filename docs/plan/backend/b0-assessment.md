# B0: backend assessment

Written on 1 January 2027 for Developer 2's approval. It is based on origin/game/phase-zero-setup at 36783a5, origin/simulator/s0-planning at c79db9e and origin/backend at 6b0b84c. No backend code exists or was written.

B0 covers the backend half of the brief's phase zero. The detailed designs are in docs/assessment/. This document says where things stand, what was found and what needs a decision. Documents 01 to 03, 05 to 07, 09, 10 and 12 are still being written or checked, so points that rest on them are marked as open.

## 1. The repository today

main holds one empty commit. Nothing has been merged into it, so each workstream sits on its own branch.

| Branch | What it holds |
|---|---|
| game/phase-zero-setup | The frozen brief, planning files, integration research, nine spike scripts, document 13 |
| simulator/s0-planning | A plan for an event simulator, a provisional contract and a scenario list |
| backend | Backend planning files and a guide for agents |

The only code is the game side's nine Python scripts in spikes/, which are throwaway tests and may not become product code. There is no service, API, database model, test suite, package file or build configuration on any branch. web/, site/, services/, integrations/, contracts/ and tools/ do not exist.

The simulator is a third workstream that neither set of instructions mentions. It works in tools/simulator/ and says it will not write code before the P0 approval.

## 2. State of the backend architecture

No backend architecture has been approved. What exists falls into three groups.

| Status | Items |
|---|---|
| Approved | The brief. One local user first (D-G03). Claude Code first. Tenant identity only from credentials. The technologies in D-B02, which Developer 2 chose. |
| Proposed | Document 04. The simulator's contract. Ownership of contracts/. Separate records for delivered and acted on. |
| Undefined | API, event schema, states, command format, authentication, errors, versions, database schema |

Three facts from the research limit any design.

- Claude Code can be held, blocked or corrected only when one of its hooks fires. A message cannot interrupt a long answer in the middle.
- A correction can be delivered and ignored. The game side's tests saw this.
- When an agent is killed there is no closing event, so silence has to be recognised and shown as unknown.

## 3. Ownership

| Area | Owner | Status |
|---|---|---|
| web/, site/: classroom, characters, animation, camera, interface | Developer 1 | Agreed |
| services/: APIs, WebSocket, states, commands, detection, database | Developer 2 | Agreed. The folder is created in B1. |
| integrations/: connector, hooks, skills, MCP server, SDKs | Developer 2 | Agreed. The folder is created in B1. |
| contracts/: API, events, states, commands, errors | Developer 2 writes, Developer 1 approves each change | Accepted by backend |
| tools/simulator/, docs/handoffs/simulator/ | Simulator session | Accepted by backend, waiting for game |
| docs/plan/ except backend/, docs/PROJECT_JOURNAL.md, .gitignore | Developer 1 | Accepted by backend |
| docs/plan/backend/, docs/handoffs/backend/ | Developer 2 | Agreed |
| docs/BRIEF.md | Nobody. It is frozen. | Agreed |
| AGENTS.md | Developer 2, changes announced first | Proposed |
| Database and connector configuration | Developer 2 | New, for B1 |
| Shared root files, such as a Docker file or automated checks | Asked for in a note before creation | Proposed |

## 4. APIs and event contracts

None is approved and none is implemented.

| Contract | Source today | Next step |
|---|---|---|
| Event envelope and raw event types | Simulator, 0.1-provisional | Document 05 accepts, changes or rejects each part |
| Agent states and alerts | Example animations in the brief, two-axis proposal from the simulator | Document 05 |
| Command types, life cycle, ordering | Simulator, 0.1-provisional | Document 06 |
| Request and response for each interaction | Nothing | Document 06 |
| Live updates to the browser | Update types proposed by the simulator, transport proposed in 04 | Documents 04 and 05 |
| REST endpoints and error format | Nothing | Document 06, then contracts/ |
| Authentication | A principle only | Document 10 |
| Platform capabilities | Game research, simulator profiles | Document 02 |

Each of the nine interactions needs a backend operation. This is the starting position for document 06.

| Interaction | Backend operation | Answer |
|---|---|---|
| Spank | Deliver corrective feedback | Later. "Delivered" and "acted on" are reported separately. |
| Praise, Kiss | Store positive feedback, with the gesture as a separate field | Immediate when stored. Any delivery to the agent is separate. |
| Assign homework | Assign a task | Later, when the agent starts it |
| Talk | Deliver a message | Later |
| Inspect | Read stored data | Immediate |
| Timeout | Pause | Later, when the connector confirms it is holding a call |
| Resume | Resume | Later |
| Dismiss | Disconnect or cancel, as two operations | Later |

## 5. Missing backend functionality

All fifteen capabilities in Developer 2's instructions are missing. The question is how well each is understood.

| Capability | Ready to build after approval? | Phase |
|---|---|---|
| Agent registration and discovery | Yes, for Claude Code | B1 |
| Session tracking | Yes. The hooks report it. | B1 |
| Event logging and history | Yes, once 05 is approved | B1 |
| Authentication and authorisation | Yes, in a small local form | B1 |
| Lifecycle management | Partly. Ending an agent differs by platform. | B2 |
| Tasks and execution monitoring | Partly. No platform reports a percentage of progress. | B2 |
| Tool activity | Yes. Some refused calls have no closing event. | B2 |
| Communication and orchestration | Unclear. The brief names orchestration but does not define it. | B2 |
| Real-time state updates | Yes, once 05 is approved | B3 |
| Command execution and acknowledgement | Yes, within what each platform allows | B3 |
| Human intervention and approvals | Partly. Answering a permission request remotely has not been tested. | B3 |
| Behavioural monitoring | Yes, with fixed rules | B4 |
| Anomaly detection | Partly. Baselines need history first. | B4 |
| Performance and resource monitoring | Partly. A token source for Claude Code is being checked. | B4 |
| Feedback management | Storing it, yes. Reusing it later has a policy question. | B4 |

## 6. Conflicts found

| No. | Conflict | Response |
|---|---|---|
| 1 | The simulator and document 05 were defining the same contract at the same time | Resolved for now. Document 05 must answer the simulator's draft point by point, and one contract results. |
| 2 | Developer 2's technologies differ from section 7 of the brief, and the full set does not fit in this computer's memory | Settled by D-B07: a reduced set for the first release |
| 3 | main is empty, so every branch starts from nothing and shared files are copied by hand | Merge game/phase-zero-setup first, then backend, then simulator. Each owner approves their own. |
| 4 | Frontend integration comes only in B5. Mistakes in the contract would surface late. | Agree the contract before B1, test both sides against the same examples from B1, and keep B5 for joining the real systems |
| 5 | B2 runs agents before B3 adds command acknowledgement, which running them depends on | Move the command record and acknowledgement into B2, and keep live updates to the browser in B3 |
| 6 | Authentication is tested in B6 but not built in any phase | Build it in B1 and test it there |
| 7 | The brief starts with creating an account, and a local release has none | Record a departure from the brief, with Developer 1's agreement |
| 8 | Anthropic's directory rules forbid listed software to use stored conversation content to change Claude's behaviour across sessions | Settle in document 10 before building stored feedback |
| 9 | The names spank and kiss may change | Neutral command names, with the gesture as a separate field |
| 10 | "Timeout" is both an interaction and a command result | Call the command pause |

## 7. Proposed backend architecture

Document 04 has the detail and the failure cases. The first release has three parts on the user's computer.

1. The connector, in Python, receives hook calls from agents, answers them, removes content and secrets, and carries commands.
2. The backend, in Python with FastAPI, stores events, works out state, runs detections, handles commands and serves the API and WebSocket.
3. PostgreSQL is the only permanent store. Every record carries a tenant from the start.

The connector is separate because an agent's tool call waits for its answer. It has to keep answering while the backend restarts. If the connector stops, agents carry on and are shown as unknown.

Developer 2's chosen technologies are judged as follows. Developer 2 accepted this table on 1 January 2027 (D-B07).

| Technology | Recommendation |
|---|---|
| Python, PostgreSQL | First release |
| D3.js | First release, for charts, if Developer 1 agrees |
| gRPC | Later, when connectors run on other computers. WebSocket until then. This one is close. |
| Neo4j | Later, if a real query needs it. It needs at least 2 GB of memory. |
| Docker | Later, for hosting and automated checks |
| LangGraph | Later, when a review has several steps |
| scikit-learn | Later, when there are labelled alerts to evaluate it with |
| Amplify | Later, for the marketing site and a hosted web client. Its server code runs on Node.js, not Python. |
| FastAPI | Add. The brief names it. |

## 8. Dependencies

| Needed from | What | Needed by |
|---|---|---|
| Developer 2 | The decisions in section 10, and the phase zero approval | Before B1 |
| Developer 1 | Approval of the contract in 05 and 06, document 08's state needs, and agreement on D3.js | Before B1 |
| Simulator | Synthetic events that follow the approved contract | B1 onwards, useful but not blocking |
| Backend to simulator | A test mode, a test credential and a clock that tests can control | B1 to B3 |
| This computer | Python 3.12 or later and PostgreSQL, neither set up yet | Start of B1, with permission to install |
| Claude Code | Documented hooks. A change there can break the connector. | Always |

## 9. Roadmap

Each phase ends with a handoff note and waits for approval.

| Phase | Result | Finished when |
|---|---|---|
| B0 | This assessment, the backend documents and a contract both developers approve | Every backend document passes its checks and Developer 2 types the P0 approval |
| B1 | Service, database, sign-in, registration, sessions, event intake, and the approved contract in contracts/ | A real Claude Code session appears with its history, repeated events are stored once, and two test tenants cannot see each other |
| B2 | Tasks, tool activity, lifecycle, and the command record with acknowledgement | Every command reaches one final status, and none succeeds before it is confirmed |
| B3 | Live updates over WebSocket, reconnection, and commands from the browser | A client that loses its connection recovers the correct state |
| B4 | Rules, baselines, feedback and metrics | Each detection is tested on cases that should and should not raise it, with results labelled synthetic |
| B5 | Real frontend joined to real backend | All supported interactions work end to end with a real agent |
| B6 | Full failure, security and load testing | Results are measured and reported with the computer used |

Tests are written in every phase. B6 adds the tests that need the whole system.

## 10. Decisions by Developer 2

All three recommendations were accepted on 1 January 2027 and are recorded as D-B07, D-B08 and D-B09. The P0 approval is separate and has not been given.

1. Accept the reduced first release in section 7, with Neo4j, gRPC, Docker, LangGraph, scikit-learn and Amplify moved to later phases?
2. Accept the changes to the phase order in conflicts 4, 5 and 6?
3. What does orchestration mean for the first release? The recommendation is assigning tasks and recording dependencies between them, without agents starting other agents.
