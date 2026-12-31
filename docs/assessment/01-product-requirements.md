# 01 Product requirements

Draft for review, 2027-01-01. Drafted by Developer 2's side, to be reviewed by Developer 1's side.

## What the product is

Puppet Master lets one person supervise real AI coding agents from a classroom in the browser, where every student is a real, connected agent. It shows what each agent is doing, says so when it cannot tell, and lets the user step in. The game-like form makes supervision pleasant. It must never make it less truthful.

The first release serves one local user on one Windows computer, with Claude Code sessions that the user opens. The brief describes a commercial service for many customers, and that comes later. The reason is that monitoring and stepping in must first be shown to work.

The first users are independent developers and AI enthusiasts who run several agents at once. Teams and organisations follow, once accounts and hosting exist.

## How to read the requirements

First means the first release, and the phase is the one in document 11. Later means after it. No means that we advise against it, with the reason below. Lead is the developer who answers for the requirement. The column Brief gives the section, and the position of the item within its list where there is one.

Requirements led by Developer 1 are taken from the brief as they stand. Developer 1 defines them in document 08, and this document adds no design detail. Their phase is Dev 1, because Developer 1 plans that work.

## Connecting agents

| ID | Requirement | Brief | Priority | Phase | Lead | Test |
|---|---|---|---|---|---|---|
| R-01 | Every student is a real, connected agent. Samples are labelled as samples. | 1 | First | B1 | Developer 2 | No agent can exist without a registration. Data from a synthetic connector is always marked. |
| R-02 | Claude Code sessions opened by the user can be connected | 2 | First | B1 | Developer 2 | A real session appears with its history |
| R-03 | OpenAI Codex can be connected | 2 | Later | | Developer 2 | The tests of R-02 and document 02 pass with a real Codex session |
| R-04 | Cursor, now Grok Build, can be connected | 2 | Later | | Developer 2 | The same, on each of its two surfaces |
| R-05 | ChatGPT can be connected where supported | 2 | No | | Developer 2 | See "Requirements we challenge" |
| R-06 | Custom agents and other frameworks can be connected through a documented interface | 2 | Later | | Developer 2 | A small sample agent passes the contract tests |
| R-07 | Integrations are available as an installable package. MCP servers, skills and SDKs are offered where they add something. | 2 | First for the Claude Code plugin, later for the rest | B5 | Developer 2 | A person who has not seen it before installs it from the instructions |
| R-08 | The user installs the program, creates a classroom, approves a project, and the agent then appears by itself | 2, steps 1 to 5 | First | B5 | Developer 2 | From an empty computer to a visible agent, with no account needed |
| R-09 | Agent activity is reflected in real time | 2, step 6 | First | B3 | Developer 2 | An event at the connector reaches the browser within 1 second in 95 of 100 cases, measured on one computer. This is a proposed target. |
| R-10 | The user's own configuration is preserved, and agents carry on working if Puppet Master fails or is removed | 2, 3 | First | B1 | Developer 2 | Settings are compared before installing and after removing. An agent finishes its work with the connector stopped. |
| R-11 | Each agent shows which actions its platform supports, and why others are missing | 2 | First | B2 | Developer 2 | The capabilities match document 02 for every command |

## Agent profiles

| ID | Requirement | Brief | Priority | Phase | Lead | Test |
|---|---|---|---|---|---|---|
| R-12 | Name | 3, 1 | First | B1 | Developer 2 | It is saved and returned |
| R-13 | Character appearance | 3, 1 | First | Dev 1 | Developer 1 | To be defined in document 08. The backend stores the choice without reading it. |
| R-14 | Role and responsibilities | 3, 2 | First | B2 | Developer 2 | Saved and returned |
| R-15 | Knowledge and reference material | 3, 3 | Later | | Developer 2 | It reaches a session only with consent, and the user can see the exact text |
| R-16 | Instructions and behavioural guidelines | 3, 4 | First, as a record. Supplying them to the agent is later. | B2 | Developer 2 | Saved, and the interface does not claim that the agent has them |
| R-17 | Assigned tasks | 3, 5 | First | B2 | Developer 2 | See R-37 |
| R-18 | Permitted tools and actions | 3, 6 | First, for detection only | B4 | Developer 2 | A tool call outside the list raises task_deviation |
| R-19 | Expected outcomes, as a named check for a task | 3, 7 | First | B2 | Developer 2 | A task with a check finishes only when the check has passed or the user accepts it |
| R-20 | Performance history | 3, 8 | First | B4 | Developer 2 | Figures match the stored events, and missing token use is shown as unknown |
| R-21 | Task dependencies | 3, 9 | First | B2 | Developer 2 | A dependent task is not sent before the first is finished. A circle is refused. |
| R-22 | Feedback history | 3, 10 | First | B4 | Developer 2 | Every spank, praise and kiss is listed with its result |

## Classroom

| ID | Requirement | Brief | Priority | Phase | Lead | Test |
|---|---|---|---|---|---|---|
| R-23 | A stylised 3D classroom that runs in the browser | 4 | First | Dev 1 | Developer 1 | To be defined in document 08 |
| R-24 | The user plays a teacher-like character, moved with WASD | 1, and 4, 2 | First | Dev 1 | Developer 1 | To be defined in document 08 |
| R-25 | Third-person camera controls | 4, 1 | First | Dev 1 | Developer 1 | To be defined in document 08 |
| R-26 | Interactive characters and objects | 4, 3 | First | Dev 1 | Developer 1 | To be defined in document 08 |
| R-27 | Character customisation | 4, 4 | For Developer 1 to decide | Dev 1 | Developer 1 | To be defined in document 08 |
| R-28 | An individual desk for each student | 4, 5 | First | Dev 1 | Developer 1 | To be defined in document 08 |
| R-29 | Real-time character animations, following the behaviour table | 4, 6 and the table | First | Dev 1 | Developer 1 | Each row follows the state, signal or moment in section 3 of document 05, tested with its scenarios |
| R-30 | Dynamic interactions between characters | 4, 7 | For Developer 1 to decide | Dev 1 | Developer 1 | To be defined in document 08 |
| R-31 | Several connected agents in one classroom | 4, 8 | First | B3 and Dev 1 | Developer 2 for the data, Developer 1 for the display | Several simulated agents keep their own states without mixing |
| R-32 | Every state, signal and moment comes from a real event or a named signal. If there is none, the state is unknown. | 4 | First | B1 | Developer 2 | The scenarios in document 05 pass, including lost connections and killed agents |
| R-33 | Entertainment is distinguishable from real alerts | 4 | First | Dev 1 | Developer 1 | To be defined in document 08 |

## Interactions

| ID | Requirement | Brief | Priority | Phase | Lead | Test |
|---|---|---|---|---|---|---|
| R-34 | Spank sends corrective feedback, with new instructions if wanted | 5, 1 | First | B2 | Developer 2 | The text reaches a running session, and delivery is confirmed separately from sending |
| R-35 | Praise records positive feedback | 5, 2 | First | B2 | Developer 2 | It is stored, and nothing claims that the agent knows |
| R-36 | Kiss records positive feedback, with a humorous reward animation | 5, 3 | First | B2 and Dev 1 | Developer 2 for the record, Developer 1 for the animation | The backend part as R-35. The rest is for document 08. |
| R-37 | Assign homework gives the agent a task | 5, 4 | First | B2 | Developer 2 | The command succeeds only when the agent has started on it |
| R-38 | Talk sends the agent a message, which is saved as its instruction (see R-87) | 5, 5 | First, one way | B2 | Developer 2 | Delivery is confirmed. The interface says where to read the reply. |
| R-39 | Inspect shows the current task, activity history and performance | 5, 6 | First | B3 and B4 | Developer 2 | The data matches the stored events, and says when it was read |
| R-40 | Timeout holds the next action | 5, 7 | First | B2 | Developer 2 | Success only when a call is waiting. At the limit only that call is refused, and the user is told. |
| R-41 | Resume continues a held agent | 5, 8 | First | B2 | Developer 2 | The held call runs |
| R-42 | Dismiss disconnects the agent, or requests cancellation. These are two separate commands. | 5, 9 | First | B2 | Developer 2 | After disconnecting, the agent still works and nothing more is collected. Cancel ends the turn at the next tool call. |
| R-43 | Every command has an acknowledgement, a final status, a time limit and failure handling. None shows success before confirmation. | 5 | First | B2 | Developer 2 | The command scenarios in document 06 pass |
| R-44 | Feedback is stored for good, until the user deletes it or its retention ends | 5 | First | B2 | Developer 2 | It is still there after a restart |
| R-45 | Feedback can be supplied to later sessions, as a separate choice that is off by default | 5 | Later, unless Developer 2 decides otherwise | | Developer 2 | Nothing is supplied without consent, and the user can read the exact text |
| R-46 | The product never says that feedback retrains the model | 5 | First | Dev 1 and B2 | Both, each for their own texts | All texts are read before release |

One requirement was added by Developer 1's owner after the brief (D-G14).

| ID | Requirement | Brief | Priority | Phase | Lead | Test |
|---|---|---|---|---|---|---|
| R-87 | Messages typed or spoken to an agent are saved as its instructions, delivered where the platform allows, and shown as sent, delivered and acted on | D-G14, not in the brief | First, for the session in progress. Later sessions depend on Q-B07. | B2 and Dev 1 | Developer 2 for saving and delivery, Developer 1 for typing and speech | An instruction to an idle agent, an ended session and an unsupported platform is saved in each case, and none is shown as delivered |

## Behavioural intelligence

Each detection has its method, warm-up and failures in document 07. The test for all of them is the same: recorded cases where it must fire, where it must not, and just below its limit.

| ID | Requirement | Brief | Priority | Phase | Lead | Test |
|---|---|---|---|---|---|---|
| R-47 | Task deviation, limited to broken profile rules | 6, 1 | First | B4 | Developer 2 | As above |
| R-48 | Repetitive tool usage | 6, 2 | First | B4 | Developer 2 | As above, including polling with changing results |
| R-49 | Unnecessary operations | 6, 3 | First | B4 | Developer 2 | As above |
| R-50 | Abnormal token and resource use, limited to tokens | 6, 4 | First | B4 | Developer 2 | As above, and shown as unavailable without telemetry |
| R-51 | Execution time anomalies | 6, 5 | First | B4 | Developer 2 | As above, and silent during warm-up |
| R-52 | Repeated failures | 6, 6 | First | B4 | Developer 2 | As above |
| R-53 | Conflicting outputs, limited to work on the same files | 6, 7 | First | B4 | Developer 2 | As above, with two agents |
| R-54 | Duplicate work | 6, 8 | First | B4 | Developer 2 | As above, with two agents |
| R-55 | Performance degradation | 6, 9 | First | B4 | Developer 2 | As above, and reset by a change of model |
| R-56 | Positive performance deviations | 6, 10 | First | B4 | Developer 2 | As above, and never without a verified result |
| R-57 | The engine learns what is usual for each agent from its own history | 6 | First | B4 | Developer 2 | Baselines of two agents do not affect each other |
| R-58 | Every signal shows its evidence, and the user can mark it correct or wrong | 6 | First | B4 | Developer 2 | A signal without evidence is refused |

## Platform, security and privacy

| ID | Requirement | Brief | Priority | Phase | Lead | Test |
|---|---|---|---|---|---|---|
| R-59 | Sign-in and authorisation | 7, 1 | First, for one local user. Accounts later. | B1 | Developer 2 | A request without a valid sign-in is refused, also from another program on the computer |
| R-60 | Secure agent registration | 7, 2 | First | B1 | Developer 2 | An unknown or revoked connector is refused |
| R-61 | Management of integrations: connect, pause, revoke and remove | 7, 3 | First | B1 | Developer 2 | Nothing is collected after pausing. Nothing remains after removal. |
| R-62 | Event intake | 7, 4 | First | B1 | Developer 2 | An event sent twice is stored once. A field outside the contract is refused. |
| R-63 | Real-time communication in both directions, which recovers after a lost connection | 7, 5 | First | B3 | Developer 2 | After a break, the browser shows the right state without a gap |
| R-64 | Management of agent state | 7, 6 | First | B1 | Developer 2 | See R-32 |
| R-65 | Task management | 7, 7 | First | B2 | Developer 2 | See R-21 and R-37 |
| R-66 | Behavioural anomaly detection | 7, 8 | First | B4 | Developer 2 | See R-47 to R-58 |
| R-67 | Command delivery and acknowledgement | 7, 9 | First | B2 | Developer 2 | See R-43 |
| R-68 | Management of feedback and memory | 7, 10 | First, except supplying it to later sessions | B2 | Developer 2 | See R-44 and R-45 |
| R-69 | Classroom management | 7, 11 | First, with one classroom. Several later. | B1 | Developer 2 | The classroom survives a restart |
| R-70 | Subscription management | 7, 12 | Later | | Developer 2 | To be defined with the commercial release |
| R-71 | Tenant isolation, present in the data from the start | 7, 13 | First | B1 | Developer 2 | Two test tenants cannot read each other's rows, by any request |
| R-72 | Audit log | 7, 14 | First | B2 | Developer 2 | Every command and change of consent is found there, and no one can alter an entry through the product |
| R-73 | Only authorised data is collected, and the user can configure how much | 7 | First | B1 | Developer 2 | Without consent nothing leaves the connector. The two levels match document 10. |
| R-74 | Safeguards against sending source code, secrets or sensitive information, and protection of credentials | 7 | First | B1 | Developer 2 | Marked false secrets placed in files, prompts and outputs appear in no event, log or database |
| R-75 | The user can export and delete everything | 7 | First | B5 | Developer 2 | After deleting, a search of the database finds nothing |
| R-76 | The architecture can grow into a service for many customers | 7 | Later | | Developer 2 | Load tests with stated assumptions, before hosting |

The brief asks us to evaluate technologies, and document 04 does so. The first release uses Python, FastAPI, PostgreSQL and WebSocket. The technology of the web client is Developer 1's choice.

## Commercial model

Both developers have dropped the commercial model (D-B22, D-G21). Puppet Master is free, for friends who work on the same projects. R-77 to R-79, R-83 and R-84 are therefore withdrawn, and so is R-70. R-82 becomes the main use and follows B3. The rows stay here so that the brief can still be traced.

| ID | Requirement | Brief | Priority | Phase | Lead | Test |
|---|---|---|---|---|---|---|
| R-77 | Recurring subscriptions | 8 | Later | | Developer 2 | A test payment starts and ends a plan |
| R-78 | Limits by number of connected agents | 8, 1 | Later | | Developer 2 | The limit is enforced by the backend. Document 13 doubts that this is a good basis for charging. |
| R-79 | Advanced behavioural intelligence as a paid part | 8, 2 | Later | | Developer 2 | The backend grants it by plan |
| R-80 | Historical analytics | 8, 3 | Later | | Developer 2 | Longer retention follows the plan and the user's consent |
| R-81 | Custom classrooms and characters | 8, 4 | Later | Dev 1 | Developer 1 | To be defined by Developer 1 |
| R-82 | Team collaboration | 8, 5 | After B3 (D-B22) | | Developer 2 | Two members see one classroom, each with their own rights |
| R-83 | Enterprise integrations | 8, 6 | Later | | Developer 2 | To be defined with the first such customer |
| R-84 | Access controls for organisations | 8, 7 | Later | | Developer 2 | A role without a right is refused by the backend |

## The assessment itself

| ID | Requirement | Brief | Priority | Phase | Lead | Test |
|---|---|---|---|---|---|---|
| R-85 | The fourteen documents are complete and separate verified facts from assumptions and experiments | 9 | First | Phase zero | Developer 2, except 08 and 13 by Developer 1 | Both developers review them. Every assumption has an identifier. |
| R-86 | Claude Code comes first, with monitoring and stepping in shown to work before other platforms are added | 9 | First | B5 | Developer 2 | Every included interaction works from the classroom to a real session and back |

## Requirements we challenge

ChatGPT as a student (R-05). An ordinary conversation is visible to us only when ChatGPT calls one of our own tools, so its state would be unknown nearly all the time (document 02). We advise leaving it out rather than showing something untrue.

Creating an account first (R-08). A local program does not need one, and asking for it would slow down the first experience. It returns with hosting. This departs from step 1 of the brief and is open as Q-B10.

Pausing execution (R-40). No platform we studied documents a pause in the middle of a response. What we can do is hold the next tool call.

Talking directly with the agent (R-38). Messages arrive after a delay, or only when the user next types if the agent is idle and waking is off. The reply is not collected.

Cancelling (R-42). In sessions that the user opened, it takes effect only at the next tool call. Stopping at once needs sessions that Puppet Master starts itself, in the second release.

Detecting deviation and conflict in general (R-47, R-53). Without reading contents, only broken rules and shared files can be detected. We advise keeping the privacy and describing the detections honestly.

A service for many customers from the start (R-76). The data is separated by tenant from the first day, because that is hard to add later. The rest waits until the first release has proved useful.

## How we will know that it works

These are measures and not promises, and no target has been set because nothing has been measured yet.

- How often the state shown was wrong, compared with recordings of real sessions
- How many corrections were delivered, and how many of the behaviours corrected did not come back
- The share of signals that users mark as wrong, for each kind
- Whether people who try it still use it after some weeks, counted only with their consent

## Decisions still needed

| Question | Who | Recommendation |
|---|---|---|
| Approval of phase zero, and of the contract in documents 05 and 06 | Both | After review |
| May feedback and saved instructions be supplied to later sessions? (Q-B07) | Developer 2 | As a separate option, off by default |
| Is the account step dropped for the local release? (Q-B10) | Both | Yes |
| May the agent's last reply be collected with its own consent, so that Talk works both ways? | Developer 2 | Not in the first release |
| The product name, and the words spank and kiss for a paying audience (Q-B03, document 13) | Both | The contract does not depend on the words, so this need not hold up the backend |
| The brief describes a classroom, and document 11 notes that a preview shows an office. Which is it? | Developer 1 | One description before the first release |

## Needs from other documents

| Document | What is assumed here | What breaks if it is wrong |
|---|---|---|
| 02, 03 | The support levels and routes | R-34 to R-42 |
| 04, 09, 10 | The architecture, data and consent levels | R-59 to R-76 |
| 05, 06, 07 | The states, commands and detections | R-29, R-32, R-43 and R-47 to R-58 |
| 08 | It defines everything marked as Developer 1's | R-23 to R-33 have no test yet |
| 11 | The phases B1 to B6 | The column Phase |
| 13 | What customers pay for | R-77 to R-84 |
