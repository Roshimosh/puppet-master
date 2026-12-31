# Simulator S0: assessment and plan

Status: approved by the owner on 1 January 2027 (S-D01 in [decisions.md](decisions.md)). Revised the same day against backend at 6b0b84c and game/phase-zero-setup at 36783a5. No implementation code exists, and none will be written before the owner types "APPROVED: P0".

The proposed contract is in [provisional-contract.md](provisional-contract.md) and the scenarios are in [scenarios.md](scenarios.md).

## What the repository contains

main holds one empty starting commit. game/phase-zero-setup holds the frozen brief, the game manager's plan, the integration research, document 13 and the integration spikes. backend holds AGENTS.md, the backend plan and its phase zero brief, and four backend workers are writing documents 01 to 07, 09, 10, 12 and 14. Neither branch is merged into main. web/, site/, services/, integrations/, contracts/ and tools/ do not exist yet.

## Contract status

| Contract | Status | Source |
|---|---|---|
| Event schema | Undefined. Document 05 is being written. | Document 05, backend |
| Agent states | Names fixed: idle, working, waiting, in timeout, failed, finished, unknown. Entry and exit rules undefined. | docs/plan/backend/briefs/p0-parallel.md |
| Command and feedback contract | Statuses fixed: pending, acknowledged, then succeeded, failed, unsupported or timed out. Semantics undefined. | Same brief, then document 06 |
| Transport and API | gRPC from connector to backend, WebSocket from backend to browser. Service definitions undefined. | Same brief, then document 04 |
| Authentication | Undefined. The rule that identity comes only from credentials is set. | Document 10 |
| Ownership of contracts/ | Agreed: backend writes, game approves | AGENTS.md |
| Local single user first | Approved | D-G03 |
| "Delivered" and "acted on" kept separate | Proposed by game | Phase zero handoff, item 4 |
| Names of spank and kiss | Waiting for the owner | Q5 |

Since this was first written the backend has fixed state names, command statuses, transport and the Python stack. Version 0.2 of the provisional contract uses them. The fields, rules and service definitions are still undefined. The simulator will therefore keep its own provisional schemas in one replaceable folder and switch to contracts/ when that exists.

## Ownership

The owner assigned the simulator tools/simulator/, docs/handoffs/simulator/ and the branch prefix simulator/. None of these conflicts with the current ownership table. The game manager is asked to add them to that table, because the simulator may not edit it. Simulator identifiers use the prefix S.

## Main design decision: the simulator plays two different roles

In production, an agent's connector sends raw events, and the backend derives states and anomaly signals from them for the game. These are two separate streams, and the simulator must not mix them.

| Mode | The simulator stands in for | It emits |
|---|---|---|
| Standalone | Both sides | Both streams, to files or the terminal |
| Game development | The backend | Derived states, signals and command updates |
| Backend testing | The agents and their connectors | Raw events and command acknowledgements only |

In backend testing mode the simulator never sends an anomaly signal or a state. If it did, the backend would be tested on answers it had been handed.

The cost is that game mode needs a small state reducer of its own, which could drift from the real one. To limit that, the reducer will be tested against the same example sequences as the backend's, and it will be replaced if the backend publishes a reusable one.

## Architecture

1. The clock and scheduler keep simulated time, and order events by time and then by sequence number.
2. Agent models each hold one agent's task, tools, usage, errors, feedback and connection.
3. Scenarios are data files that change what an agent does. They never set a state or an anomaly directly.
4. The recorder writes the true event log, the inputs and the ground-truth labels as separate files.
5. The fault layer sits after the recorder and duplicates, delays, reorders, drops or damages what is delivered. The true log stays intact, so tests can compare the two.
6. The reducer turns raw events into game-facing states.
7. Adapters translate to the contract version in use and handle transport.
8. The command line tool controls a running simulation.

### Reproducibility

Each agent has its own random stream, derived from the seed and the agent's identifier, so adding an agent does not change the others. Timestamps come from simulated time. The same version, configuration, seed and inputs must give a byte-identical true log. Commands from a person are recorded with their simulated time, so a live session can be replayed. Network timing in the live modes is not deterministic, and tests of determinism will use the log and not the socket.

Repeating a seed also repeats event identifiers, which a backend would rightly reject as duplicates. Each run sent to a backend therefore gets a new namespace for identifiers, unless the test asks for the old one.

### Simulated speed

Game mode can run faster than real time. Backend mode defaults to normal speed, because the backend's heartbeat and command timeouts use the real clock. Faster backend tests need a clock the backend lets tests control.

### Safety

- Every event is marked synthetic, and agent names carry a visible "SIM" prefix.
- Servers listen on the loopback address only.
- Backend mode has no default target. A target outside this computer has to be allowed by name.
- Credentials come from the environment and are never logged. The simulator creates none.
- Payloads are invented text. Real prompts, source code or recorded sessions are never used.

## Stack recommendation

The owner approved Python for the simulator (S-D01), and the backend's stack is also Python (D-B02). The simulator uses Python 3.12 or later, with JSON Schema for contracts, pytest for tests, and as few other packages as possible.

The datasets feed anomaly detection work, which will probably be in Python, and the brief lists Python and FastAPI for the backend. The game does not need to share a language, because it reads JSON. The disadvantage is that the game developer has to install Python for live mode. Recorded sequences that the web client can play as plain files reduce this.

TypeScript was the alternative, because it would let the engine run inside the browser. It was not chosen. gRPC in backend mode adds the grpcio package at S4.

## Problems found in the requirements

These need a decision from the owner of the relevant document. The simulator's provisional answer is stated for each.

1. "Timeout" has two meanings: the interaction that pauses an agent, and the terminal status of a command that got no answer. The provisional command is called pause, and the button can still say Timeout.
2. Dismiss covers disconnecting an agent and cancelling its work. The provisional contract has two commands.
3. The names of spank and kiss may change. The provisional commands are feedback.corrective and feedback.positive, with the gesture as a separate field, so a rename does not break the contract.
4. Task progress has no known source. The research found no platform that reports a percentage. The simulator will report observed steps and give a percentage only when the task has a declared number of steps. The game should not depend on a percentage.
5. Token use is not available everywhere. The research saw it in Codex hooks and lists no source for Claude Code. Simulated Claude Code agents will leave it empty until the backend verifies one. The resource scenario also uses call counts and durations.
6. Marking an event with its scenario name would give the detector the answer. Events say only that they are synthetic. Scenario names and labels go to a separate file.
7. A held Claude Code agent is released when the hook reaches its timeout, 600 seconds by default according to the documentation. A pause can therefore lapse, and the game needs to show that.
8. A correction can be delivered and ignored. Simulated feedback has a configurable chance of being ignored. Any such figure is a test setting and not a measured rate.

## Roadmap

Each phase ends with a handoff note and waits for approval. S1 onwards also needs the phase zero gate.

| Phase | Result | Needs | Accepted when |
|---|---|---|---|
| S0 | These documents | Nothing | Both managers have answered the requests in the handoff note |
| S1 | Engine, raw events, recorder, all 14 behaviour scenarios | Gate. Document 05 preferred, provisional contract otherwise. | Same seed gives identical logs in two separate processes, every event passes its schema, and each scenario's evidence is asserted by a test |
| S2 | Commands, acknowledgements, failures, feedback | Document 06 or the provisional contract | Every command reaches each possible terminal status in a test, and no success appears before confirmation |
| S3 | Reducer, live game feed, presets for 1, 5, 10, 25 and 50 agents, recorded files for the web client | Transport from document 04, states agreed with game | The game client shows all states and command results with no backend running |
| S4 | Backend mode and the 12 fault scenarios | A backend that runs, a test credential, document 10 | The contract suite runs against the backend, and each fault gives its documented outcome |
| S5 | Labelled datasets, replay, load measurements | Document 07 for the features and labels | Datasets regenerate identically from their recorded parameters, a test finds no label in the feature files, and measurements state the machine used |
| S6 | Guides and final verification | S1 to S5 | A person who did not build it completes the setup guide |

S1 and S2 can go ahead on the provisional contract. S3 and S4 should not, because that would spread unapproved shapes into other people's code.

## Risks

| Risk | Response |
|---|---|
| The provisional contract becomes the real one by accident | The version string contains "provisional", the files stay in one folder, and S3 and S4 wait for approval |
| The game is tuned to behaviour that real agents never show | Platform profiles allow only what the research supports, and are checked against real recorded shapes once the backend has a connector |
| Good results on synthetic data are read as accuracy | Datasets carry a notice, and reports use the word synthetic beside every figure |
| The simulator's reducer and the backend's disagree | Shared example sequences, run by both |
