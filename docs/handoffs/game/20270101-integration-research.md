# Integration research handed to the backend manager

This is evidence for documents 02 and 03, not the documents themselves. Documentation was read on 1 January 2027. Spikes ran the same day on macOS with Claude Code 2.1.358 and codex-cli 0.179.0. "Spike" means the capability was seen working. "Docs" means it was read in official documentation and not tested. All spike tasks were synthetic, and the samples are small.

## Claude Code

| Finding | Evidence |
|---|---|
| Hooks report session start and end, prompts, tool calls, permission requests, subagents and turn ends. Common fields include session_id, cwd and transcript_path. | Spike observe; [hooks](https://code.claude.com/docs/en/hooks) |
| PreToolUse can deny a call or rewrite its input. | Docs, same page. The deny was also seen in spikes. |
| A PreToolUse hook that waits holds the agent before its next tool call. Held for 19 seconds, then the run completed normally. | Spike pause |
| The hold ends at the hook's timeout, 600 seconds by default, and the call then goes ahead unless onFailure is "block". | Docs, same page. Not tested. |
| Returning continue false with a deny ends the turn at the next tool call. | Spike stop |
| Text can be added to Claude's context after a tool call or at session start. | Spike feedback_routes |
| An asyncRewake hook that exits with code 2 wakes an idle session. It answered within about 4 seconds in two runs. | Spike idle_wake, background session |
| `claude agents --json` lists sessions, interactive ones included, as busy, waiting or idle. It is the documented way to read state from outside. | Spike failure crash; [agent view](https://code.claude.com/docs/en/agent-view) |
| `claude stop` ends background sessions. | Spike idle_wake |
| Each session has an inbox socket that a script may post to. The message format is not documented, so treat it as experimental. | Docs, not tested; [messaging](https://code.claude.com/docs/en/cross-session-messaging) |
| Channels can push messages and relay permission prompts, but they are a research preview, and a custom channel needs a development flag. | Docs, not tested; [channels](https://code.claude.com/docs/en/channels) |
| The Agent SDK gives the host process streaming input, interrupt() and permission callbacks for sessions it started. | Docs, not tested; [SDK](https://code.claude.com/docs/en/agent-sdk/typescript) |
| An MCP server received only its own handshake, tool list and tool call. It did not see the Bash call or the file read. | Spike mcp_view |

### Does Claude act on a correction?

A sensible correction ("list the outputs in reverse order") was sent through each route.

| Route | Haiku | Sonnet |
|---|---|---|
| No correction, as a control | 0 of 4 | 0 of 2 |
| Added after a tool call | 4 of 4 | 2 of 2 |
| Added after a tool call, tool introduced at session start | 4 of 4 | 2 of 2 |
| Added after a tool call, tool introduced in CLAUDE.md | 4 of 4 | 2 of 2 |
| Reason for refusing a tool call | 2 of 4 | 2 of 2 |
| Blocking the end of the turn | 4 of 4 | 2 of 2 |
| Added at the start of a session | 4 of 4 | 2 of 2 |

A correction with no visible purpose ("end with the word PINEAPPLE") was followed 2 of 2 times on each route on Haiku, except 1 of 2 as a refusal reason. An earlier single run with vaguer wording was delivered and ignored, and Claude said it did not come from the user. So a command can be delivered without being obeyed, and refusal reasons should not carry feedback.

### Traps for the state machine

- A tool call that was refused for lack of permission produced PreToolUse and PermissionRequest, then only PostToolBatch. There was no PostToolUse, PostToolUseFailure or PermissionDenied for it.
- UserPromptSubmit also fires when Claude Code starts a turn itself, so it does not prove that a person typed.
- Stop fired twice in one run, because a background subagent finished after the first Stop. Read background_tasks before showing a task as finished.
- When the process was killed there was no SessionEnd. The last event was PreToolUse, and the session disappeared from `claude agents --json`. Silence needs its own state.
- A stopped background session still read "done" with no status 3 seconds after `claude stop`.
- With hooks pointed at a dead address the session still completed. Losing the connector does not stop the agent, but we go blind.

## Codex

| Finding | Evidence |
|---|---|
| On a thread our own app-server started, turn/steer changed the running answer, turn/interrupt ended the turn, and a new turn then worked. | Spike app_server; [app server](https://learn.chatgpt.com/docs/app-server) |
| thread/status/changed reported active and idle. A waitingOnApproval flag is documented. | Spike for active and idle, docs for the flag |
| Hooks work. A 5 second hold and a correction after a tool call both took effect in one run. | Spike hooks_exec; [hooks](https://learn.chatgpt.com/docs/hooks) |
| PostModelRequest carries a token_usage field. | Spike hooks_exec |
| Users must review and trust each hook before it runs. The spike skipped this with a flag meant for automation. | Docs, same page |
| Hosted tools such as web search do not trigger tool hooks. | Docs, same page |
| `codex queue` queues a message for an existing session. | Command help only, not tested |

## Cursor, now Grok Build

Cursor's documentation address redirects to Grok Build. Nothing here was tested.

- The Agents Window still reads .cursor/hooks.json, and its hooks can block tools and send a follow-up message when the agent stops ([hooks](https://docs.grok.com/build/agents-window/hooks)).
- Hook payloads include the user's email address, so the connector must drop it.
- The terminal version uses a different hook format and ignores the output of passive events ([terminal hooks](https://docs.grok.com/build/features/hooks)).
- The Cloud Agents API can list, stream, steer and cancel. Cancelling is final for that run ([API](https://docs.grok.com/build/agents-window/cloud-agent/api/endpoints)).

## ChatGPT

- The MCP specification says servers should not be able to read the whole conversation ([architecture](https://modelcontextprotocol.io/specification/2025-06-18/architecture)). Expect a ChatGPT student to show only calls to our own tools.
- Workspace agents can be triggered through an API, with run status in beta. The answer cannot be retrieved ([trigger runs](https://developers.openai.com/workspace-agents/trigger-runs)).

## Distribution and terms

- Anthropic's directory refuses plugins with hooks or a local MCP server from organisations that are not verified. Our own marketplace has no submission step ([publishing](https://code.claude.com/docs/en/plugins/publish)).
- We may not offer Claude.ai login, or collect or store Claude.ai credentials, and we may not use the Claude Code name or logo in our product name ([terms](https://code.claude.com/docs/en/legal-and-compliance)).
- OpenAI's directory requires plugins suitable for ages 13 to 17, bars behavioural profiling unless it is disclosed and user-controlled, and does not allow selling subscriptions inside a plugin ([guidelines](https://developers.openai.com/plugins/plugin-guidelines)). The first point matters for the "spank" and "kiss" names.

## Not tested

Sessions open in a terminal, the inbox socket, channels, the Agent SDK, holds longer than 20 seconds, remote approval of permission prompts, attaching to a Codex session we did not start, and anything on Windows or Linux.
