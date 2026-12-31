# 03. Integration mechanisms and recommended architecture

Status: draft for review, 2027-01-01. Lead: Developer 2. It answers item 3 of the brief. Document 02 gives the resulting mark for each platform and interaction.

All web pages were read on 2027-01-01. Statements about Claude Code hooks come from its [hooks reference](https://code.claude.com/docs/en/hooks) unless another source is given. Spike W is our Windows spike in integrations/spikes/claude-code-windows/ (Claude Code 2.1.337). Spike 1 is the spike by Developer 1 on macOS. Assumptions are listed at the end.

## The answer in short

Use hooks to see and control Claude Code, telemetry for token use, and one Python connector that answers both. Do not use an MCP server or a skill in the first release, because neither can see a session. Use the Agent SDK later, as a second kind of student that Puppet Master starts itself and can therefore interrupt.

For a session that is already running:

| Command | Session the user opened | Session started by our program |
|---|---|---|
| Timeout | Holds the next tool call. Nothing stops a response or a call that is already running. | The same, and it can also be interrupted |
| Resume | Answers the held call, which then runs. After a refusal, wakes the session with a message. | The same, or a new message |
| Talk | Arrives after the running tool call, or wakes an idle session if our waiting hook is running | A new message at any time. It is read at the next boundary. |
| Dismiss: disconnect | Always possible. The agent carries on. | The same, but our program must then keep it running or close it |
| Dismiss: cancel | Ends the turn at the next tool call. The session stays open. Only the user can stop it at once, with Esc. | An interrupt ends the turn at once |

This document agrees with documents 04 and 10 on the main design and differs on six points, set out near the end. The most important is that waking an idle session needs a second command hook, on Stop.

## Claude Code hooks

### Events

Every payload carries session_id, transcript_path, cwd and hook_event_name. Most also carry prompt_id and permission_mode. Hooks inside a helper add agent_id and agent_type. The table lists the fields that matter in addition.

| Event | Added fields | Can it block or change something? |
|---|---|---|
| SessionStart | source, model | Adds context. Cannot block. Command and MCP tool hooks only. |
| Setup | trigger | Adds context. Not needed. |
| UserPromptSubmit | prompt | Can block the prompt or add context. Also fires for turns that Claude Code starts itself. |
| UserPromptExpansion | command_name, command_args, prompt | Can block |
| PreSkillShellCommand | The command | Can block |
| PreToolUse | tool_name, tool_input, tool_use_id | Can allow, deny, ask, change the input or add context. Waiting holds the call. |
| PermissionRequest | tool_name, tool_input, permission_suggestions. No tool_use_id. | Can allow or deny for the user. Cannot override a deny rule. |
| PermissionDenied | tool_name, tool_input, reason | Can ask for a retry. Auto mode only. |
| PostToolUse | tool_name, tool_input, tool_response, tool_use_id, duration_ms | Cannot undo. Can add context or replace the output that Claude sees. |
| PostToolUseFailure | tool_name, tool_input, tool_use_id, error, is_interrupt, duration_ms | Adds context |
| PostToolBatch | tool_calls | Can stop the turn before the next model request |
| Notification | notification_type, message | No |
| MessageDisplay | delta | Changes the display only |
| SubagentStart | agent_id, agent_type | Adds context |
| SubagentStop | agent_id, agent_type, last_assistant_message, background_tasks | Can make the helper continue |
| TaskCreated, TaskCompleted, TeammateIdle | Task or teammate details | Can block |
| Stop | stop_hook_active, last_assistant_message, background_tasks, session_crons | Can make Claude continue, at most 8 times in a row |
| StopFailure | error, error_details | No |
| Interrupt | source, reason, via | No. Needs version 2.1.335. |
| PreCompact, PostCompact | trigger | PreCompact can block |
| PreModelSwitch, PostModelSwitch | The models | The first can block, the second adds context |
| ConfigChange | source, file_path | Can block most changes |
| CwdChanged, DirectoryAdded, FileChanged, InstructionsLoaded | Paths | No |
| WorktreeCreate, WorktreeRemove | Worktree details | Can make either fail |
| Elicitation, ElicitationResult | The MCP server's question or the answer | Can answer or decline |
| SessionEnd | reason | No. All its hooks share 1.5 seconds by default. |

The recommendation lists the ones the first release needs.

### What a hook cannot do

- It does not fire between tool calls. A long response gives no chance to act.
- PreToolUse does not fire for files that the user mentions with @, so it is not a complete record of what was read.
- Hooks report no token use for a turn.
- If the user has switched on the Bash sandbox, the address of an HTTP hook must be on its list of allowed hosts. The installer must check this and tell the user.
- A process that is killed sends no SessionEnd. We saw this on Windows (spike W), as Developer 1 did on macOS.
- In a terminal, hooks do not run until the user has trusted the folder. In `claude -p` they run without asking.

### How a hold behaves

| Situation | Result | Evidence |
|---|---|---|
| Held for 90 seconds, then released | The same call ran and finished within 0.3 seconds | Spike W |
| The hold passes the hook's timeout, default setting | The call ran. The user's pause was lost without a sign. | Spike W, 5 second limit |
| The same with onFailure set to "block" | The call was refused, and the reason named the timeout | Spike W |
| An interrupt during a hold | The turn ended in 0.03 seconds. The held call did not run. | Spike W |
| The connector is not running | The agent worked normally | Spike W |
| `claude agents --json` during a hold | It says busy, as it does for ordinary work. Only the connector knows that a call is held. | Spike W |

A hook's default timeout is 600 seconds, and a larger one can be set. We did not test a hold longer than 90 seconds (A-A-007).

A long pause should not depend on one open connection. Shortly before the limit, the connector should refuse the call with the words "The user has put this session on hold. Do not retry. End your turn and wait for a message." In spike W the model did so, and a later message woke it and the call ran. That is a request to the model and not a barrier. The certain version adds continue: false to the refusal, which ended the turn by itself. Developer 2 has since decided that only the waiting call is refused and the turn goes on (D-B18). The words must therefore say that this action was refused and must not be retried, and not that the turn should end. That wording has not been tested.

### Ending a turn has no Stop event

When a refusal with continue: false ended the turn, no Stop hook fired (spike W). The connector must record the end of the turn itself. Without this, document 05 would show the student as working until a check corrected it.

### Reaching an idle session

A command hook can have asyncRewake set. It then waits in the background, and if it exits with code 2, Claude Code starts a turn with the text the hook printed. We put such a hook on Stop. It asked the connector for a message and waited. A message woke a program-started session in about 0.04 seconds and a background session in about 0.2 seconds (spike W). Developer 1 saw the same on macOS.

There are three limits.

- Only command hooks have this setting. An HTTP hook cannot do it.
- The hook's timeout applies. When it passes, the session can no longer be reached until its next turn ends.
- In a `claude -p` run with ordinary input, the waiting hook held back the final result and the exit until it was closed (spike W, 15 seconds). Installed for everyone, it would make users' own scripts appear to hang. The waiter must close at once in those runs. Telemetry can name how a session was launched, in app.entrypoint, when OTEL_METRICS_INCLUDE_ENTRYPOINT is set ([telemetry](https://code.claude.com/docs/en/monitoring-usage)), but this may arrive too late for the first turn (A-A-008). Until this is solved, the waiter should be a separate choice for the user.

### Delivered and acted on

| Route for a correction | Followed, Haiku | Followed, Sonnet |
|---|---|---|
| None | 0 of 4 | 0 of 2 |
| Context added after a tool call | 4 of 4 | 2 of 2 |
| The reason given with a refusal | 2 of 4 | 2 of 2 |
| Blocking the end of the turn | 4 of 4 | 2 of 2 |
| Context at session start | 4 of 4 | 2 of 2 |

These are Developer 1's counts (spike 1). They are too few to give rates. They do show that a refusal should stop an action, and that the correction itself should travel as added context. The connector can confirm that it answered the hook. Whether the agent followed the correction can only be judged from later events, and often cannot be told.

## Other ways into a running Claude Code session

| Route | What it does | Use it? |
|---|---|---|
| `claude agents --json` | Lists sessions as busy, waiting or idle. It is documented for use by programs and sees terminal sessions as well. | Yes, as the check in document 05 |
| `claude stop` | Stops a background session. The listing still read done about two seconds later, although SessionEnd had arrived (spike W). | Yes, for background sessions only |
| Channels | Pushes messages into a session. It is a research preview, and a channel outside the approved list needs a flag with "dangerously" in its name ([channels](https://code.claude.com/docs/en/channels)). | No |
| The session's message socket | Documented for Claude's own messages between sessions. The format of a message is not documented ([messaging](https://code.claude.com/docs/en/cross-session-messaging)). Experimental, and we did not try it. | No |
| Mods | Code inside Claude Code that can submit a prompt. Powerful, but it runs with all the user's rights in the user's session. | Not now. Reconsider if the waiter fails in practice. |

There is no documented way to stop a response in a terminal session from outside.

## The Agent SDK compared with the interactive tool

| Question | Interactive tool | Agent SDK |
|---|---|---|
| Who starts the session? | The user | Our program. It cannot attach to a session in a terminal. It can only continue the saved conversation in a new process. |
| What do we see? | Hooks, the session check and telemetry | Every message, tool call and result, as well as hooks |
| Interrupt | Not from outside | interrupt(). It ended a turn in 0.08 seconds during a tool call (spike W, using the message format the SDK uses). |
| New message | At a boundary, or through the waiter | At any time while the input is open |
| Permission requests | The user answers in the terminal. A PermissionRequest hook can answer first. | Our program answers |
| Token use | Telemetry | In the result of each turn |
| Sign-in | The user's own | An API key. A product may not offer Claude.ai sign-in ([terms](https://code.claude.com/docs/en/legal-and-compliance)). |

In the Python version, SessionStart and SessionEnd are not available as callbacks ([SDK hooks](https://code.claude.com/docs/en/agent-sdk/hooks)). The program knows both anyway, because it starts and ends the session. We tested the message format through `claude -p`, not the SDK package itself.

The brief asks us to preserve the user's existing environment. SDK sessions replace it, so they should be an addition for users who want an agent they can stop at once.

## Where token use comes from

This answers the simulator's question. The dependable source is telemetry for sessions we did not start, and the SDK result for sessions we did.

| Source | Session we did not start | Session we started | Documented and stable? |
|---|---|---|---|
| Hook payloads | No token use for a turn | The same | Documented, but not a source |
| Telemetry, the api_request event | Yes, if it was switched on before the session began | Yes | Documented. One event for each request to the model, with input, output and cache tokens, model, session and an estimated cost. |
| Transcript file | The numbers are there | The same | Not stable. The [documentation](https://code.claude.com/docs/en/sessions) says the format is internal and changes between versions. Do not use it. |
| Result of the Agent SDK or `claude -p` | No | Yes | Documented. The usage field covers the main agent in that turn. The field for each model, and the cost, also include helpers and add up over the session ([cost](https://code.claude.com/docs/en/agent-sdk/cost-tracking)). |
| Status line | Yes | No | Documented, but there is only one and it belongs to the user |

In spike W, telemetry and the results gave the same total for one session, 133,247 tokens counting input, output and both kinds of cache. That is one session without helpers. Telemetry was sent every second there; the default is 5 seconds. The cost is always an estimate and never a bill.

Three conditions apply. Telemetry must be set in the user's settings or environment, because a repository's settings cannot switch it on. It carries the user's email address and account identifiers, which the connector must drop. And a user who already sends telemetry somewhere else must not have that replaced: the installer should stop and leave token use unavailable.

## MCP

An MCP server sees the connection being opened, the request for its tool list, and calls to its own tools. It does not see the conversation, other tools or whether the agent is busy. The [MCP architecture](https://modelcontextprotocol.io/specification/2025-06-18/architecture) states that servers should not be able to read the whole conversation or see into other servers, and Developer 1's spike showed the same. It cannot hold, wake or stop anything.

| Question | Local server, started by the agent | Remote server |
|---|---|---|
| Sign-in | Inherits what is in its settings or environment | OAuth 2, with the sign-in started by the user ([MCP in Claude Code](https://code.claude.com/docs/en/mcp)) |
| What is stored | Its entry in the settings | Claude Code stores the tokens |
| Revoking | Remove the entry | Remove the entry, and revoke the token at our server as well, because Claude Code does not do that |

An MCP server would be useful later for one thing: letting an agent ask Puppet Master a question or report a finished task. A tool that fetches corrections would conflict with rule 2F of the directory policy quoted in document 10, so we do not propose one.

## The connector: sign-in, storage and removal

Sign-in, in the first release. The user installs the program, chooses an agent and a project, and approves. The connector makes its own random token for hooks. The connector's link to the backend is a WebSocket with a separate credential, as document 04 decides. Nobody signs in to Claude through us, and we never read Claude's own credentials.

What is on disk:

| Item | Where | Protection |
|---|---|---|
| Hook entries | The user's Claude Code settings, or our plugin | They name an address and an environment variable, not the token |
| Hook token | See point 3 of the differences below | Limited in what it permits |
| Backend credential and fingerprint key | The connector's folder | Windows data protection, as in document 10 |
| Events waiting to be sent, and saved commands | The connector's folder | Already reduced to the allowed fields |

Removal. Pausing stops the connector from recording. Revoking makes the backend refuse the credential, after which the connector deletes its queue and token. Uninstalling removes the hook entries, telemetry settings and stored files. Each of these leaves the agent working. If hook entries are left behind by accident, the hooks fail and the agent carries on, except for any hook set to block on failure.

## The same questions for the other platforms

| Question | Codex | Grok Build (formerly Cursor) | ChatGPT | Custom agents |
|---|---|---|---|---|
| Events | Hooks for sessions, prompts, tools, permissions, helpers, model requests and turn ends ([hooks](https://learn.chatgpt.com/docs/hooks)). Hosted tools such as web search fire none. | Two sets of hooks, one for the [Agents Window](https://docs.grok.com/build/agents-window/hooks) and one for the [Terminal UI](https://docs.grok.com/build/features/hooks) | Calls to our own tools only | What the agent sends |
| Block or change an action | PreToolUse can deny, change the input or add context. PermissionRequest can allow or deny. | Agents Window: before a tool, command, file read or prompt. Terminal UI: PreToolUse and UserPromptSubmit only. | No | If the agent asks first |
| Pause and resume | A waiting PreToolUse hook held for 5 seconds (spike 1). On a timeout the call can run. | Assumed to work the same way (A-A-003 in document 02). failClosed makes a timeout block. | No | If the agent waits for our answer |
| Cancel | turn/interrupt for sessions on our [app server](https://learn.chatgpt.com/docs/app-server). Otherwise no. | Cloud agents only ([API](https://docs.grok.com/build/agents-window/cloud-agent/api/endpoints)). The cancelled run cannot continue. | No | At the agent's next check |
| New instruction | turn/steer and turn/start on our app server. For other sessions, a Stop hook, or `codex queue` ([commands](https://learn.chatgpt.com/docs/developer-commands?surface=cli)). A background hook does not start a turn. | Cloud agents: steer. Agents Window: after a tool call, or a follow-up when a turn ends. | [Workspace agents](https://developers.openai.com/workspace-agents/trigger-runs) can be triggered. The answer cannot be fetched. | If the agent reads commands |
| Attach to a session we did not start | We found no documented way, except that a user can point their terminal at our app server | None found for local sessions | No | It registers with us |
| What an MCP server sees | Its own tools | Its own tools | Its own tools | Its own tools |
| Sign-in for our connector | Our own token. Each hook must also be reviewed and trusted by the user. | Our own token. Terminal UI project hooks need the folder to be trusted. Cloud agents need the user's API key. | OAuth 2.1 to our server ([authentication](https://developers.openai.com/plugins/build/auth)) | A token we issue |
| What we store | As for Claude Code | As for Claude Code. An API key would add a serious secret. | Tokens on a public server, which a local release does not have | A token on their side, a hash on ours |
| Revoking | Remove the hooks and the token | The same. The user revokes the API key at the provider. | The user disconnects, and we revoke the token | We refuse the token |
| Program-started or interactive | The app server gives the full stream and control. Hooks give part of both. | `grok -p` or `grok agent stdio` gives a stream to whoever started it ([scripting](https://docs.grok.com/build/cli/headless-scripting)) | No equivalent | The same interface for both |
| Token use | A usage event on the app server, and a PostModelRequest hook | Cloud agents: a usage request. Local: not found. | No | If reported |

Three remarks.

Codex documents its app server as mainly for development and says it may change without notice. The version installed here, 0.77.0, is too old to show hooks in its help. Testing on Windows needs an update, which is Developer 2's decision.

Grok Build's payloads include the user's email address, which the allowed-field list drops. It also reads Claude Code's hook files: the Agents Window does so by default ([third-party hooks](https://docs.grok.com/build/agents-window/reference/third-party-hooks)). Our Claude Code hooks could therefore start reporting Grok Build sessions as Claude Code. The connector must check the shape of the payload and not trust the address it arrived at (A-A-009).

For custom agents we propose three levels, declared at registration: reports events; also asks before each tool call; also reads commands. Each level switches on the interactions it can honestly support.

## Recommended architecture

| Mechanism | First release | Role |
|---|---|---|
| HTTP hooks | Yes | Events, holds, refusals and added context |
| Command hook on SessionStart | Yes | The only simple way to see a session begin |
| Command hook on Stop with asyncRewake | Yes, as a choice for the user | Talk, homework and resume for an idle session |
| Telemetry | Yes, as a choice for the user | Token use, and when a permission was answered |
| `claude agents --json` | Yes | Finds sessions that vanished or went quiet |
| Agent SDK | Second release | Students that Puppet Master starts and can interrupt |
| MCP server | Later | Lets an agent report to us. Never for monitoring. |
| Skill | No | A skill is text that Claude may read. It cannot observe or enforce, and one that fetched feedback would conflict with the policy. |
| Codex hooks and app server | After Claude Code | The same connector with a second adapter |
| Grok Build hooks, custom agents | After a spike for each | The same |

The hook entries for the first release:

| Event | Type | Timeout | On failure |
|---|---|---|---|
| SessionStart | Command, program and arguments without a shell | 5 seconds | Continues. It cannot block. |
| PreToolUse | HTTP | 600 seconds, answered by the connector before the limit | Continue. Setting this explicitly needs version 2.1.295. |
| PermissionRequest | HTTP | 2 seconds | Continue |
| UserPromptSubmit, PostToolUse, PostToolUseFailure, PermissionDenied, PostToolBatch, SubagentStart, SubagentStop, Stop, StopFailure, Interrupt, Elicitation, ElicitationResult | HTTP | 2 seconds | Continue |
| SessionEnd | HTTP | 1 second | Continues. It cannot block. |
| Stop, second entry | Command with asyncRewake, program and arguments without a shell | Long, to be measured | Nothing is lost except the waiter |

They should be shipped as a plugin from our own marketplace, so that the user can see, disable and remove them in one place. Developer 1 found, and we confirmed, that Anthropic's directory refuses plugins with hooks from organisations that are not verified, while a marketplace of our own has no submission ([publishing](https://code.claude.com/docs/en/plugins/publish)).

## Where this agrees and disagrees with documents 04 and 10

We agree on these points:

- HTTP hooks are the right default. A refused connection leaves the agent working, which spike W confirms on Windows.
- No feature needs the transcript file. Token use comes from telemetry. We recommend never opening it, without the exception document 10 leaves open.
- Carry-over of feedback stays separate and off by default. We read rule 1G ourselves, and it does bar software from trying to change Claude's behaviour across sessions. The technique works, so this is a matter of policy and not of ability.
- The connector should refuse before the hook's limit, and MCP comes later.

We differ on these:

1. SessionStart is not the only command hook. Waking an idle session needs asyncRewake, which only command hooks have. Without it, talk, homework and resume cannot reach a session the user opened until the user types something. Stop is not one of the events that block on Windows without Git Bash, and onFailure has no effect on it, so the promise that agents work without us still holds.
2. The hook token cannot be limited to sending events. Answers to hooks carry corrections and refusals, and the waiter collects messages. Anyone holding the token can therefore also read messages waiting for a session, use them up, or make a delivery look confirmed. The accurate rule is: it may send events and collect answers for one named session, and it may never create a command, release a hold or read history. Messages must therefore contain nothing secret.
3. The token's place is not settled. HTTP hooks take it from an environment variable. Putting that variable in the user's settings file stores the token as plain text there, which document 04 rules out. A plugin can keep a secret in Claude Code's own store, but the documentation promises it to command hooks and not to the headers of HTTP hooks ([plugin settings](https://code.claude.com/docs/en/plugins/manifest-reference)). This needs a small spike (A-A-010). If it fails, the choice is a plain-text token with the limits in point 2, or command hooks everywhere, which start a program for every tool call. We would choose the first.
4. The command path in document 04 ends with "the next hook call". It needs a second route for idle sessions, through the waiter. A message is confirmed as delivered when the following UserPromptSubmit arrives, not when the waiter collects it.
5. Two seconds is right for PermissionRequest only if the user answers in the terminal. Answering from the classroom works (spike W, answered at once by the connector), but waiting for a person needs a long timeout, and we do not know whether the terminal shows its own question meanwhile (A-A-011). We recommend that the first release only reports that approval is needed.
6. The connector must report the end of a turn that it ended itself, because no Stop event follows. This is a request to document 05.

The decision that agents do not start other agents fits this design. Homework goes to one session chosen by the user, and dependencies between tasks are records in the backend.

## Assumptions

| ID | Assumption | How to settle it |
|---|---|---|
| A-A-007 | A hook can hold for close to 600 seconds and a waiter for hours, on Windows, without other effects. | One long run of each |
| A-A-008 | The connector can recognise a `claude -p` run early enough to close the waiter. | A spike with OTEL_METRICS_INCLUDE_ENTRYPOINT set |
| A-A-009 | A Grok Build payload can be told from a Claude Code payload when it arrives through Claude Code's hook file. | A Grok Build spike |
| A-A-010 | A plugin's stored secret can be used in the header of an HTTP hook. | Install a test plugin once permission is given |
| A-A-011 | While a PermissionRequest hook waits, the user can still answer in the terminal. | One session with a person at the keyboard |

A-A-001 to A-A-006 are in document 02. Experimental behaviour that we name but do not rely on: the session's message socket, and channels, which are a research preview.

## Needs from other documents

| Document | What is assumed here | What breaks if it is wrong |
|---|---|---|
| 04 | The link is a WebSocket, and the command path gains the route through the waiter. | Talk and homework cannot reach idle sessions. |
| 05 | turn.ended can come from the connector, and hold.engaged is sent only when a call is waiting. | A student stays working after we ended its turn, or appears held when it is not. |
| 06 | Delivery has its own confirmation for each route, and a message for an idle session can wait. | Success is shown too early. |
| 09 | Token use may be missing, and the stored cost is marked as an estimate. | Charts show zero where nothing is known. |
| 10 | The token rule is reworded as in point 2, and the installer never replaces a user's telemetry settings. | The threat table promises more than the design gives. |
| 11 | Agent SDK sessions come after hooks, and three small spikes are planned: the token in a plugin, the waiter in scripts, and a session with a person at the keyboard. | The first build meets these questions late. |
