# 04. System architecture

Status: draft for review, 2027-01-01. Lead: Developer 2. It answers item 4 and section 7 of the brief.

The first release serves one local user. The design below runs on that user's computer, and the last section says what changes for multi-tenant SaaS. All web pages were read on 2027-01-01. Claims marked assumed or experimental are listed at the end.

Developer 2 accepted the recommendations on technology in this document on 2027-01-01 (D-B07). The connector link in the first release is therefore WebSocket.

## The answer in short

The first release needs three things running: a connector, a backend and PostgreSQL. The connector receives hook calls from the agents, answers them, removes content and secrets, and passes what is left to the backend. The backend stores it, works out state and alerts, and sends live updates to the browser.

Both technology lists agree on Python and PostgreSQL. FastAPI and WebSocket from the brief should be added to Developer 2's list. Neo4j, Redis, Docker, LangGraph and scikit-learn do not earn a place in the first release, and gRPC is a close call. These are decisions for Developer 2, set out at the end. Nothing has been dropped.

The full stack does not fit on the 8 GB development computer. The reduced one should, but this has to be measured once code is approved.

## The two technology lists compared

| Technology | Brief, section 7 | Developer 2 | Recommendation | Reason, and the simplest alternative |
|---|---|---|---|---|
| Python | Yes | Yes | First release | Both agree. It is not installed on the development computer yet. Use one version, 3.12 or later, because scikit-learn 1.10 needs it if it is added later ([package index](https://pypi.org/project/scikit-learn/)). |
| PostgreSQL | Yes | Yes | First release | Both agree. It enforces tenant separation inside the database, which the later SaaS relies on. SQLite is simpler, as explained below. |
| WebSocket | Yes | In the draft design | First release | The browser needs live updates and sends commands. One connection does both. |
| FastAPI | Yes | Not mentioned | First release | One Python server can offer the API, the WebSocket and the hook endpoint. Writing this by hand would save nothing. |
| React, TypeScript, Three.js, React Three Fiber | Yes | Not mentioned | Developer 1 decides | The backend only needs a browser client that speaks the shared contract. There is no backend objection. |
| D3.js | No | Yes | First release, for charts only | It is a low-level toolbox for SVG and Canvas and not a 3D engine ([D3](https://d3js.org/what-is-d3)). Developer 1 owns the panels, so Developer 1 should agree. Plain SVG would do for one or two small charts. |
| gRPC | No | Yes | Later, close call | Useful once connectors run on other computers. Until then a WebSocket does the same work, as explained below. |
| Docker | No | Yes | Later, for hosting and automated checks | Not suitable on this computer or as something each user must install. Run PostgreSQL directly on Windows. |
| Neo4j | No | Yes | Later, if a measured query needs it | One table and a self-join answer the first release's questions. |
| Redis | Yes | No | Later, if there is more than one backend process | One process can hold its connections in memory. PostgreSQL can carry notifications between a few processes. |
| LangGraph | No | Yes | Later, when a review has several steps | The first review is one model call with a fixed answer format. A function does that. |
| scikit-learn | No | Yes | Later, when there are labelled alerts to test against | Medians and spreads come from Python's own statistics module. |
| Amplify | No | Yes | Later, for the marketing site and hosted web client | A local release has nothing to host. It cannot run the Python services. |

### PostgreSQL or SQLite

SQLite's own guidance is that for data on the same device with few simultaneous writers it is almost always the better choice, and that it allows one writer at a time ([SQLite](https://www.sqlite.org/whentouse.html)). The busiest case in document 12 is about two events a second, so speed does not decide this.

PostgreSQL still earns its place for one reason. Its row security hides every row unless a policy allows it, so a forgotten filter returns nothing instead of another customer's data ([row security](https://www.postgresql.org/docs/current/ddl-rowsecurity.html)). SQLite has no equivalent. Building on it would mean rewriting and retesting the most dangerous part of the product when SaaS begins.

The price is installation. PostgreSQL's Windows installers are tested on Windows Server and are only expected to work on desktop Windows. A zip of the programs exists for products that want to include it ([downloads](https://www.postgresql.org/download/windows/)). If bundling proves painful for users, SQLite is the fallback.

### Neo4j

It is not needed beside PostgreSQL in the first release. The questions we can name are which agents changed the same file, which tasks depend on which, and which event led to an alert. The first is one join on the file_touch table in document 09. The others are chains, which PostgreSQL follows with recursive queries that also detect cycles ([documentation](https://www.postgresql.org/docs/current/queries-with.html)).

It would also cost more than it returns:

- It needs at least 2 GB of memory for personal use and recommends 16 GB or more ([requirements](https://neo4j.com/docs/operations-manual/current/installation/requirements/)).
- The free Community Edition allows exactly one standard database ([documentation](https://neo4j.com/docs/operations-manual/current/database-administration/)), and role-based access is an Enterprise feature ([introduction](https://neo4j.com/docs/operations-manual/current/introduction/)). Tenant separation would depend on our own queries being right every time.
- Every write and every deletion would have to succeed in two databases.

Add it when a real query across four or more steps is too slow in PostgreSQL on real data. It should then be a copy that can be rebuilt, never the main record.

### gRPC

gRPC offers typed messages, flow control and time limits, and it would suit connectors on many computers. In the first release the connector and backend share a computer. The browser contract is already JSON over WebSocket, so gRPC adds a second schema language for the same events and a second server in the backend.

The simplest alternative is for the connector to open a WebSocket to the backend and send the same JSON messages the browser uses. Python's gRPC library also marks its credentials for same-computer connections as experimental ([API](https://grpc.github.io/grpc/python/grpc.html)).

The cost of keeping gRPC is modest, so this is a preference more than a warning. The rest of this document says "the link" for the connection between connector and backend. Until Developer 2 decides, it means gRPC, as the shared vocabulary states.

### LangGraph

LangGraph is useful when a review has several steps, must pause for a person and must continue after a restart. The first release's review asks one question: does the recorded activity fit the task the user wrote? That is one call.

It also brings a privacy trap. LangGraph depends on langchain-core, which depends on the LangSmith client ([package data](https://pypi.org/pypi/langchain-core/json)). LangSmith tracing is switched on by an environment variable ([documentation](https://docs.langchain.com/oss/python/langgraph/observability)). A user who has set it for their own work could send our review data to that service without knowing. If LangGraph is adopted, the backend must clear those variables at start-up, and a test must prove it.

### Amplify

Server code on Amplify runs on Node.js 24 ([documentation](https://docs.aws.amazon.com/amplify/latest/userguide/ssr-supported-features.html)), so the Python services cannot run there. The current Amplify also includes a PostgreSQL database and sign-in ([pricing](https://aws.amazon.com/amplify/pricing/)). The backend's earlier assumption that PostgreSQL always needs another host is therefore out of date. Whether an outside Python service can connect to that database was not verified.

In the first release the local backend should serve the web client itself. A page hosted on the internet that controls agents on a private computer would let anyone who took over the site command every user's agents. Chrome also asks permission before a public site may reach the user's own computer ([Chrome](https://developer.chrome.com/blog/local-network-access)).

## Does it fit in 8 GB?

The development computer has 7.4 GB usable. It had 0.9 GB free when measured during this work, with other programs running.

| Part | Published figure | Consequence |
|---|---|---|
| Docker Desktop | 8 GB of system memory. For Windows 11 it lists Enterprise, Pro and Education ([requirements](https://docs.docker.com/desktop/setup/install/windows-install/)). | The computer is at or below the minimum and runs Windows 11 Home, which that list omits. The same page mentions Home elsewhere, so support is unclear. |
| Linux environment used by Docker | May take up to half of the computer's memory by default ([Microsoft](https://learn.microsoft.com/en-us/windows/wsl/wsl-config)) | Up to 3.7 GB here |
| Neo4j | 2 GB minimum, 16 GB or more recommended | More than twice what is free |
| PostgreSQL | 128 MB of shared memory by default ([documentation](https://www.postgresql.org/docs/current/runtime-config-resource.html)) | Fits. Each connection adds a little. |
| Connector and backend | None published | Assumed 100 to 300 MB together (C-A-001) |
| Browser with the 3D classroom | None published | Assumed 300 to 800 MB (C-A-002). Document 08 should measure it. |

The full stack, with Docker, Neo4j, PostgreSQL, the services and a browser, does not fit beside normal work. No measurement is needed, because Neo4j's minimum alone exceeds the free memory.

PostgreSQL run directly on Windows, with the connector and backend, comes to roughly 0.3 to 0.6 GB. That should fit if the browser is the only other large program. The first build should measure this and treat 600 MB for the three parts together as the limit.

## The parts

| Part | What it does | What it must not do |
|---|---|---|
| Hook entries in the agent's settings | Send each event to the connector on 127.0.0.1 | Contain a secret, or change the user's other settings |
| Connector (Python) | Answers hooks, checks which sessions are still running, receives token counts from telemetry, applies holds and fixed rules, removes content and secrets, keeps a short queue, carries commands | Write a raw payload to disk or a log |
| Backend (Python, FastAPI) | Stores events, works out state, runs detections, handles commands, serves the web client and API | Trust a tenant, severity or command found in an event |
| PostgreSQL | The only permanent record | Accept connections from outside the computer |
| Review step, optional | Sends a small redacted summary to a language model and stores the opinion as evidence | Act, set severity or block |
| Web client | Developer 1's classroom and panels | Decide state for itself |

The connector and backend are separate programs, although one would be simpler, for a specific reason. An agent's tool call waits for the connector's answer, so the connector must keep answering while the backend restarts, upgrades or waits for the database. It is also the part that will stay on the user's computer when the backend moves to a server.

An MCP server is not a part of the first release. Developer 1's spike showed that an MCP server saw only its own handshake, tool list and tool call. It cannot monitor anything, so it should come later as a way for agents to ask Puppet Master something.

## The path of an event

```mermaid
sequenceDiagram
    participant A as Agent
    participant C as Connector
    participant B as Backend
    participant P as PostgreSQL
    participant W as Web client
    A->>C: Hook call with the full payload
    C->>C: Check the token, holds and fixed rules
    C-->>A: Allow, deny or add context
    C->>C: Keep listed fields, remove secrets, discard the rest
    C->>C: Add to the queue on disk
    C->>B: Event over the link
    B->>B: Take tenant and connector from the credential
    B->>P: Save event and new state together
    B-->>C: Accepted, so remove it from the queue
    B->>W: Update over WebSocket
```

The agent gets its answer before anything is stored or sent, so a slow database cannot slow the agent. Each event has an identifier made by the connector. A repeat is ignored because the database refuses a second copy.

| What fails | What happens | What the user sees |
|---|---|---|
| The connector is not running | The hook's connection is refused and the agent carries on. This is the documented default for HTTP hooks ([hooks](https://code.claude.com/docs/en/hooks)), and Developer 1 saw a session complete with hooks pointed at a dead address. A refused connection took 0 to 25 milliseconds in a small test on this computer. | The agents become unknown |
| The connector hangs | The agent waits until the hook's timeout, which is 600 seconds unless set lower | The agent appears frozen. Events other than tool calls should therefore use a timeout of 2 seconds. |
| The connector stops with events queued | They are sent after it restarts, with their original times | A gap that fills in later |
| The queue is full | The oldest events are dropped and a gap event is recorded | "Some activity was not recorded" |
| The backend or the link is down | The connector keeps answering agents, applying holds and queueing | The web client says it has lost the backend |
| PostgreSQL is down | The backend does not accept events, so they stay queued | As above |
| The WebSocket drops | The client reconnects and asks for the current state, then for changes after it | "Reconnecting", and nothing appears as live |
| An event is malformed or unrecognised | Its name and a count are kept and its content is discarded | A notice that the agent's version may be newer than the connector |
| The agent is killed | No closing event arrives. Developer 1 saw this. | Crashed if a check finds the session gone, otherwise unknown after the time limit. Document 05 sets both. |

One Windows detail matters. Without Git Bash, a hook that runs a command blocks the tool call when it fails, instead of letting it proceed ([hooks](https://code.claude.com/docs/en/hooks)). That would break the promise that agents keep working without us. The documentation describes this for command hooks on tool calls, permission requests and skill commands. The design therefore uses HTTP hooks wherever it can. SessionStart accepts only command and MCP tool hooks (same page), so that one needs a small command that passes the event to the connector. It is not one of the events that can block. Document 03 adds one more command hook, on Stop. It waits in the background and wakes an idle session when a message arrives, which HTTP hooks cannot do. Stop is not one of the events that block when a hook fails on Windows. The waiter is a separate choice for the user, because it also holds back the end of the user's own claude -p runs.

## The path of a command

```mermaid
sequenceDiagram
    participant W as Web client
    participant B as Backend
    participant P as PostgreSQL
    participant C as Connector
    participant A as Agent
    W->>B: Command with its identifier
    B->>P: Save as pending, with an audit entry
    B-->>W: pending
    B->>C: Command over the link
    C->>C: Save it, ignoring repeats
    C-->>B: acknowledged
    B-->>W: acknowledged
    A->>C: Next hook call
    C-->>A: Deny, hold, or added context
    C->>B: What was done, tied to that hook call
    B->>P: Save the final status
    B-->>W: succeeded
```

For an idle session, the last steps are different. The waiter collects the message and ends, Claude Code starts a turn with it, and the UserPromptSubmit hook that follows confirms the delivery. Collection by the waiter alone is not a confirmation.

Acknowledged means that the connector has the command. Succeeded means that the connector has given it to the agent through a documented mechanism. It does not mean the agent obeyed. Developer 1's spikes include a correction that was delivered and ignored. Delivered and acted on are therefore separate facts, as document 05 proposes, and the interface should not present one as the other.

| What fails | What happens | Final status |
|---|---|---|
| The agent makes no further hook call | An idle session is woken by the waiter on Stop, if the user has switched it on. Otherwise the command waits at the connector until its time limit. | Timed out if nothing reached the agent |
| The platform cannot do it | The backend answers from the capability list without sending it | Unsupported |
| The link is down | It stays pending and is sent on reconnection if there is still time | Timed out if there is not |
| The connector stays silent after a command was handed over | The backend stops waiting after the limits in document 06 | Timed out, marked as an unknown outcome |
| The connector restarts after acknowledging | It reads its saved commands and continues | Whatever then happens |
| The connector dies during a hold | Tool calls go ahead, because hooks fail open | The timeout command keeps its status, and the agent becomes unknown. The hold must be shown as lost. |
| A hold outlasts the hook's timeout | The call goes ahead unless onFailure is "block". That field needs Claude Code 2.1.295 or later. | The connector must answer with a refusal before the limit |
| Confirmation arrives after the time limit | It is added to the record as a note | Stays timed out |
| The same command arrives twice | The connector ignores the second | No change |

Timeout is therefore a convenience and not a safety barrier. Anyone who needs certainty must accept rules that block on failure, and that means the agent stops working when Puppet Master does.

## Backend capabilities in section 7

| Capability | First release | How |
|---|---|---|
| Authentication and authorisation | A small version | The browser signs in with a one-time link from the local program. There are no accounts or passwords. SaaS uses an existing sign-in service. |
| Secure agent registration | Yes | The user approves each connector and project. See document 10. |
| MCP server and integration management | Integrations yes, MCP server later | Install, pause, check and remove the hooks |
| Agent event ingestion | Yes | The event path above |
| Real-time two-way communication | Yes | WebSocket to the browser and the link to the connector |
| Agent state management | Yes | The backend decides state by the rules in document 05 and stores it with the event that caused it |
| Task management | Yes, simple | Tasks and dependencies in PostgreSQL. No scheduler. |
| Behavioural anomaly detection | Yes, rules first | In the backend, except fixed rules that must answer a hook, which run in the connector |
| Command delivery and acknowledgement | Yes | The command path above |
| Feedback and memory management | Yes, with a limit | Feedback is stored. Supplying it to later sessions has a policy problem described in document 10. |
| Classroom management | One classroom | The table allows more. The interface needs only one. |
| Subscription management | No | Nobody pays for the local release. Use a payment provider and store only its identifiers and the plan's limits. |
| Tenant isolation | In the database from the start | Row security and tests with two tenants, although a local user has one |
| Audit logging | Yes | An append-only table |

The brief's onboarding begins with creating an account. A local release has no account to create, so its first step is installing the program. The manager should record this as a departure from the brief.

## What changes for SaaS

The connector stays on the user's computer and the backend, web client and database move to a host. These become necessary:

- Encryption on the link and real sign-in, with tokens that can be revoked.
- A container host for the Python services. This is where Docker earns its place.
- PostgreSQL notifications between backend processes, and Redis if those are not enough. A notification carries less than 8,000 bytes, so it should carry an identifier and not the event ([documentation](https://www.postgresql.org/docs/current/sql-notify.html)). FastAPI's documentation confirms that an in-memory connection list works for one process only ([FastAPI](https://fastapi.tiangolo.com/advanced/websockets/)).
- Subscription management, limits per plan, team roles and backups.
- A new consent step, because activity data will leave the user's computer for the first time.

### A classroom shared between computers

Developer 1's owner wants one classroom to show the sessions of both developers. Both developers have since agreed that this is the main use, and that it follows B3 (D-B22). It is requirement R-82. It would need a backend that both computers can reach, an account for each person, membership of one classroom with rights for each member, and an agreement from each person that the others may see their activity. The connector would not change, because it already names its own computer and carries its own credential. The tables already separate tenants and allow several members. Until then, the names and roles of the other side's agents can be read from docs/plan/backend/agents.json, which does not show live activity.

## Decisions for Developer 2

1. Neo4j: recommended for later. Keeping it now means a larger computer or a paid host.
2. Docker: recommended for hosting and automated checks, with PostgreSQL installed directly on the development computer.
3. gRPC: recommended for later, using WebSocket for the link. Keeping it is workable.
4. LangGraph and scikit-learn: recommended for later, on the conditions in the table.
5. FastAPI: recommended as an addition. Redis: not in the first release.
6. Amplify: recommended for later. The local backend serves the web client.
7. Permission to install Python and PostgreSQL on the development computer once code is approved.

## Needs from other documents

| Document | What is assumed here | What breaks if it is wrong |
|---|---|---|
| 02, 03 | Claude Code is connected through HTTP hooks, and all nine interactions can be delivered at a hook call or are marked unsupported | The connector needs another way in, such as the Agent SDK |
| 05 | Every event has a connector-made identifier and time, and a gap event exists. The draft read on 2027-01-01 agrees. | Repeats and losses cannot be detected |
| 05 | Its eight states replace the seven in the shared vocabulary | The wording of the failure tables changes, but the design does not |
| 06 | A final status never changes | The command table is wrong |
| 06 | A hold longer than the hook's timeout becomes a refusal | A long hold silently ends |
| 07 | The first release uses rules and simple statistics on activity data, without file contents or command output | More data must be collected, which changes documents 09 and 10 |
| 08 | The web client can be served as static files by the backend | The local release needs a second server |

## Assumptions

| ID | Assumption | How to settle it |
|---|---|---|
| C-A-001 | The connector and backend use 100 to 300 MB together, and PostgreSQL with a few connections uses 200 to 300 MB. | Measure the first build |
| C-A-002 | The browser uses 300 to 800 MB with the classroom open. | Developer 1 measures it for document 08 |
| C-A-003 | PostgreSQL runs reliably on Windows 11 Home without its installer. | Try it once installation is approved |
| C-A-004 | HTTP hooks fail open on Windows without Git Bash, as they do elsewhere. The documentation mentions the exception for command hooks only. | A spike with Git Bash hidden |
| C-A-005 | An outside service can or cannot reach the database included with Amplify. | Read the Amplify database guide before choosing a host |

The credentials gRPC's Python library provides for connections on the same computer are experimental.
