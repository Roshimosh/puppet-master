# 02. Integration feasibility matrix

Status: draft for review, 2027-01-01. Lead: Developer 2. It answers item 2 of the brief. Document 03 explains how each mechanism works.

## The answer in short

Claude Code can support all nine interactions with documented mechanisms, within one limit that applies everywhere: an outside command reaches an agent at its next boundary, not in the middle of a model response. Codex and Grok Build (formerly Cursor) support most of them with weaker guarantees. ChatGPT shows us only the use of our own tools, so it should not be sold as a controllable student. Custom agents can do as much as their owner implements.

Three rules follow for the product.

1. Delivered is not the same as acted on. A platform can confirm that a correction reached the agent. Only later events can show that the agent followed it. In Developer 1's spikes some corrections were delivered and ignored.
2. Timeout means that the next tool call is held. The agent can finish the sentence or the command it is on.
3. How a session was started matters as much as which platform it is. A session that we started can be interrupted at once. A session that the user opened in a terminal cannot.

## How to read the tables

| Mark | Meaning |
|---|---|
| Full | The backend operation in section 5 of the brief happens through a documented mechanism, and its outcome can be confirmed. |
| Partly | It works only for some sessions, only at some moments, or without confirmation. The method column says which. |
| Unsupported | No documented mechanism. The control must be hidden or explained. |

Evidence is one of these. Spike W is our Windows spike in integrations/spikes/claude-code-windows/. Spike 1 is the spike by Developer 1 on macOS, reported in docs/handoffs/game/20270101-integration-research.md on their branch. Docs means official documentation read on 2027-01-01 and not tested; the pages are listed below. Assumed has an identifier.

Praise, kiss and the feedback half of spank are stored by our own backend, which always works. The mark says whether the feedback can also reach a later run. Following document 10, carrying it over is a separate choice that is off by default, and a version listed in Anthropic's directory would leave it out. Kiss is praise with a different animation, so its technical answer is the same.

Dismiss has two meanings in the brief, so it has two lines: disconnecting the agent from the classroom, and requesting cancellation of its work.

## Claude Code

Ours is a session started by our program through the Agent SDK, or `claude -p` with an open input. Theirs is a session the user opened in a terminal. We had no terminal to test with, so the spike used a background session, which holds a full interactive conversation without a window (A-A-006).

| Interaction | Mark | Method and limit | Evidence |
|---|---|---|---|
| Spank | Full | The correction is added as context after a tool call, or sent as a message. A refusal reason also carries text but was obeyed less often. Acting on it is a separate, later signal. | Spike W, spike 1 |
| Praise | Full | Stored. If carry-over is on, added as context at the next session start. | Spike 1 |
| Kiss | Full | As praise. | Spike 1 |
| Homework | Partly | Ours: send a new prompt. Theirs: a waiting Stop hook wakes the idle session with the task, or a Stop hook continues the turn. It works only while the session is open and the waiter is running. | Spike W, spike 1 |
| Talk | Partly | As homework when idle. During a turn, the message arrives after the running tool call ends. No route reaches a response in progress without interrupting it. | Spike W |
| Inspect | Full | Hook events, session state from `claude agents --json`, and token use from telemetry, all from the moment of connection. Earlier history is only in the transcript, which we do not read. | Spike W, docs |
| Timeout | Partly | The PreToolUse hook does not answer, so the next tool call waits. A 90 second hold worked. A model response or a call already running continues. | Spike W |
| Resume | Full | The hook answers and the same call runs. If the hold had to end in a refusal, the session is woken with a message instead, and continuing then depends on the model. | Spike W |
| Dismiss: disconnect | Full | The connector stops listening to the session. The agent keeps working, and the interface must say so. | Spike W |
| Dismiss: cancel | Partly | Ours: an interrupt ended the turn in about 0.1 seconds, during a call and during a hold. Background: `claude stop`. Theirs: the turn can only be ended at the next tool call, and the session stays open. | Spike W |

## Codex

The version installed on the backend computer is 0.77.0, and its help shows no hooks, so nothing below was tested on Windows. Hooks need the user to review and trust each one.

| Interaction | Mark | Method and limit | Evidence |
|---|---|---|---|
| Spank | Partly | Ours, through the app server: turn/steer. Theirs: context from a PostToolUse hook. Hosted tools such as web search fire no hook. | Spike 1, docs |
| Praise | Full | Stored. If carry-over is on, supplied by a SessionStart hook. | Docs |
| Kiss | Full | As praise. | Docs |
| Homework | Partly | Ours: turn/start. Theirs: a Stop hook that continues the turn, or `codex queue`. | Spike 1 for turn/start, docs for the rest |
| Talk | Partly | Ours: turn/steer reaches the active turn. Theirs: `codex queue` queues text for an existing session. A background hook does not wake an idle session. | Spike 1 for turn/steer, docs for the rest |
| Inspect | Partly | Ours: the full event stream with token use. Theirs: hooks, without hosted tools. | Spike 1, docs |
| Timeout | Partly | A PreToolUse hook can wait. If the hook times out the call can run, and we found no setting that blocks instead, so the connector must refuse before the limit. | Spike 1 for a 5 second hold, docs |
| Resume | Partly | The hook answers and the call runs. After a refusal, the session needs a new message. | Spike 1 |
| Dismiss: disconnect | Full | The connector stops listening. | Assumed, A-A-001 |
| Dismiss: cancel | Partly | Ours: turn/interrupt. Theirs: no equivalent. A PreToolUse hook cannot end the turn, so we can only refuse each call. | Spike 1, docs |

## Cursor, now Grok Build

We checked that cursor.com/docs and docs.cursor.com redirect permanently to docs.grok.com/build, although cursor.com itself still answers. The product is documented there as Grok Build. It has two surfaces with different hook files: the Agents Window, which still uses .cursor/hooks.json, and the Terminal UI. The interface should call it "Grok Build (formerly Cursor)". Neither developer has tested anything here.

| Interaction | Mark | Method and limit | Evidence |
|---|---|---|---|
| Spank | Partly | Agents Window: context after a tool call. Terminal UI: only a refusal reason, because the output of other hooks is ignored. Cloud agents: steer. | Docs |
| Praise | Partly | Agents Window: context at session start, if carry-over is on. Terminal UI: no hook route was found. | Docs, A-A-002 |
| Kiss | Partly | As praise. | Docs, A-A-002 |
| Homework | Partly | Agents Window: the stop hook submits a follow-up message, up to five in a row by default. Cloud agents: a follow-up run. Terminal UI: only sessions we start. | Docs |
| Talk | Partly | Cloud agents: steer reaches the running turn at its next safe step. Agents Window: after a tool call or when a turn ends. Terminal UI: only sessions we start. | Docs |
| Inspect | Partly | Hooks on both surfaces. Cloud agents also report runs and token use. The local hook pages show no token use for each request. | Docs |
| Timeout | Partly | A waiting preToolUse hook, assumed to hold as in Claude Code. A timeout lets the call run unless failClosed is set. The Terminal UI limit is 5 seconds unless we set a longer one. Cloud agents have no pause. | Docs, A-A-003 |
| Resume | Partly | The hook answers. | A-A-003 |
| Dismiss: disconnect | Full | The connector stops listening. | Assumed, A-A-001 |
| Dismiss: cancel | Partly | Cloud agents: cancel a run, which is final for that run. Local sessions: we found no documented route. | Docs |

## ChatGPT

An ordinary conversation is visible to us only when ChatGPT calls one of our own tools. Workspace agents are a separate product with an API for starting them.

| Interaction | Mark | Method and limit | Evidence |
|---|---|---|---|
| Spank | Partly | The correction is returned the next time ChatGPT calls our tool. That may never happen. | Docs, A-A-004 |
| Praise | Partly | As spank. | Docs, A-A-004 |
| Kiss | Partly | As spank. | Docs, A-A-004 |
| Homework | Partly | Workspace agents only: trigger a run, continuing a conversation with a key. The answer cannot be read back. | Docs |
| Talk | Partly | Workspace agents: as homework, one way. In a conversation, only when the user acts inside our own component. | Docs |
| Inspect | Partly | Calls to our own tools, and run status in beta for workspace agents. | Docs |
| Timeout | Unsupported | We could delay only our own tool. | Docs |
| Resume | Unsupported | There is no hold to lift. | Docs |
| Dismiss: disconnect | Full | We revoke access to our server. | Assumed, A-A-001 |
| Dismiss: cancel | Unsupported | The trigger page documents starting a run and reading its status, not cancelling it. | Docs |

We agree with document 05 that ChatGPT should not be seated as a student.

## Custom agents

We define this interface, so the answer depends on what the agent's owner implements. The agent declares its capabilities when it registers, and the interface shows only those. Every line is a design proposal and none was tested (A-A-005).

| Interaction | Mark | Method and limit |
|---|---|---|
| Spank | Partly | The agent reads its commands between steps and reports delivery. |
| Praise | Full | Stored by us and, if carry-over is on, read by the agent at the start of a run. |
| Kiss | Full | As praise. |
| Homework | Partly | The agent accepts a task command. |
| Talk | Partly | As spank. |
| Inspect | Partly | We show what the agent reports, and cannot check what it leaves out. |
| Timeout | Partly | The agent asks before each tool call and waits. |
| Resume | Partly | The answer is given. |
| Dismiss: disconnect | Full | We revoke the agent's token. |
| Dismiss: cancel | Partly | The agent stops at its next check. |

## Requirements in the brief to challenge

- "The agent automatically appears" is achievable for Claude Code after one installation. In Codex the user must first trust each hook, and ChatGPT cannot do it.
- "Pause execution" should be described as holding the next action. We found no platform that documents a pause in the middle of a response.
- "Communicate directly with the agent" is a message with a delay. The interface needs a step between sent and delivered.
- Offering all five platforms as equals would be untrue. Show each student's supported controls, and start with Claude Code as the brief prefers.

## Sources

All were read on 2027-01-01. Document 03 gives the page beside each mechanism.

| Platform | Pages |
|---|---|
| Claude Code | [hooks](https://code.claude.com/docs/en/hooks), [non-interactive runs](https://code.claude.com/docs/en/headless), [background sessions](https://code.claude.com/docs/en/agent-view), [telemetry](https://code.claude.com/docs/en/monitoring-usage), [Agent SDK](https://code.claude.com/docs/en/agent-sdk/typescript) |
| Codex | [hooks](https://learn.chatgpt.com/docs/hooks), [app server](https://learn.chatgpt.com/docs/app-server), [commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli) |
| Grok Build | [Agents Window hooks](https://docs.grok.com/build/agents-window/hooks), [Terminal UI hooks](https://docs.grok.com/build/features/hooks), [scripting](https://docs.grok.com/build/cli/headless-scripting), [cloud agents](https://docs.grok.com/build/agents-window/cloud-agent/api/endpoints) |
| ChatGPT | [workspace agent runs](https://developers.openai.com/workspace-agents/trigger-runs), [plugin reference](https://developers.openai.com/plugins/reference), [MCP architecture](https://modelcontextprotocol.io/specification/2025-06-18/architecture) |

## Assumptions

| ID | Assumption | How to settle it |
|---|---|---|
| A-A-001 | Disconnecting on platforms other than Claude Code leaves the agent working normally. | A run on each platform with the connector stopped |
| A-A-002 | The Grok Build Terminal UI has no route for stored feedback except a rules file or an MCP server, neither of which we recommend. | A Terminal UI spike |
| A-A-003 | A waiting preToolUse hook holds a Grok Build call and releases it, as in Claude Code. | A spike on each surface |
| A-A-004 | ChatGPT takes notice of feedback returned inside the result of our tool. | A test with a developer account |
| A-A-005 | Owners of custom agents will add a check between steps. | A small adapter with one real agent |
| A-A-006 | A session in a terminal window behaves like the background session we tested. | One session with a person at the keyboard |

## Needs from other documents

| Document | What is assumed here | What breaks if it is wrong |
|---|---|---|
| 01 | Requirements name the supported controls of each agent, not one list for all. | The interface would promise controls that do not exist. |
| 05 | Held is a state of its own, and an agent record says how the session was started and what it supports. | Unsupported controls could not be hidden. |
| 06 | Delivered and acted on are separate, and a hold is confirmed only when a call is actually waiting. | Commands would show success too early. |
| 08 | The web client never presents a command as delivered before the backend confirms it. | The user would be told about things that did not happen. |
| 10 | Carry-over of feedback is off by default. | The marks for praise and kiss stay, but the wording changes. |
| 11 | Claude Code is the first release, and control of ChatGPT is not promised. | The plan would contain work that cannot be done. |
