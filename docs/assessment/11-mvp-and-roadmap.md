# 11. First release and roadmap

Status: draft for review, 2027-01-01. Drafted by the backend side, to be reviewed by the game side (D-G06). It answers item 11 of the brief. Rows for the web client list what the backend needs to exist, and Developer 1 plans that work.

## The first release

One user, on one Windows computer, supervises Claude Code sessions that they open themselves.

| Included | Not included yet |
|---|---|
| Installing the connector and approving a project | Codex, Grok Build, ChatGPT and custom agents |
| Live state, activity and history of each session | Sessions started by Puppet Master itself |
| Spank, praise and kiss as stored feedback, with corrections delivered to the running session | Feedback supplied to later sessions, unless Developer 2 decides otherwise (Q-B07) |
| Homework, talk, inspect, timeout, resume, disconnect and cancel, each with its real outcome | Agents that start other agents |
| Tasks with dependencies | Accounts, payments, teams and hosting |
| Detections by fixed rules and simple statistics, each with its evidence | Neo4j, gRPC, Docker, LangGraph, scikit-learn and Amplify |
| Pausing, export and deletion of data | macOS and Linux. Developer 1's spikes suggest the approach works on macOS. |

## Phases

Each phase starts only after Developer 2 approves it, and ends with a handoff note and a demonstration. Tests are written in the same phase as the code.

| Phase | Backend builds | Finished when | Needed from Developer 1 |
|---|---|---|---|
| B1 | Database, sign-in, agent registration, sessions, event intake, connector with hooks that only observe, contract files and their tests | A real Claude Code session appears with its history, an event sent twice is stored once, and two test tenants cannot see each other | Agreement to the contract in document 05 |
| B2 | Tasks and dependencies, saved instructions for each agent, holds, corrections, messages, cancel, and the command record | Every command reaches one final status, and none succeeds before the agent's side has confirmed it | Agreement to document 06 |
| B3 | Live updates over WebSocket, recovery after a lost connection, commands from the browser, sample data for the web client | A client that loses its connection recovers the right state without a gap | A client that connects to the test server |
| B4 | Detections, usual behaviour of each agent, feedback history and metrics | Each detection is tested on cases that should and should not raise it. Results are labelled synthetic. | Nothing |
| B5 | Fixes found when the real web client meets the real backend, and the installer | Every included interaction works from the classroom to a real session and back | The web client |
| B6 | Failure, security and load tests over the whole product | Results are measured and reported with the computer used | A build to test with |

B4 does not depend on B3, so they can be exchanged if the web client needs more time.

Puppet Master is free and meant for friends who work on the same projects (D-B22). The shared classroom therefore comes directly after B3, before B4. Its steps are written down when B3 is nearly finished.

## B1 in small steps

Each step is a separate branch with its own tests, and can be shown on its own.

1. The backend starts, creates its tables in its own PostgreSQL data folder, and answers a health check.
2. Tenants, sign-in with a one-time link, connector credentials and row security. The test uses two tenants.
3. The contract files, agreed by both developers, and tests that refuse anything outside them.
4. Event intake and the state rules, tested with the example events of document 05.
5. The connector, with hooks that only observe. It keeps the listed fields and discards the rest, as document 10 requires.
6. A real Claude Code session, seen from start to end.

Steps 1 and 2 do not depend on the contract. Step 3 needs Developer 1's agreement.

## What must be in place

| Need | State on 2027-01-01 |
|---|---|
| P0 approval by Developer 2 | Given on 2027-01-01 for steps 1 and 2 of B1 (D-B16) |
| Documents 01, 05, 06 and 07 | Written. 05 and 06 need Developer 1's agreement. |
| Python 3.12 or later | 3.13 is installed on the backend computer |
| PostgreSQL | 18 is installed there. The project uses its own data folder and port, so existing databases are not touched. |
| Python libraries, chiefly FastAPI and a PostgreSQL driver | Downloaded in B1, after the approval |
| Memory | About 0.7 GB was free when checked. In B1, the idle backend used about 49 MB and its database about 33 MB of private memory. |

## After the first release

The order depends on what users ask for. Each technology returns when its condition in document 04 is met.

1. Sessions that Puppet Master starts, which can be stopped at once.
2. Codex, then Grok Build and custom agents, after a test of each.

Payments, plans and customer accounts are dropped (D-B22).

## Largest risks to this plan

- The contract is not agreed, and both sides build on different versions. Step 3 of B1 exists to prevent this.
- A change in Claude Code breaks the hooks. The marker test in document 10 is run against each new version.
- The computer runs out of memory. It is measured in the first step of B1.
- The brief describes a classroom, and the preview shows an office. The backend works with either, but one product must be described before the first release.
