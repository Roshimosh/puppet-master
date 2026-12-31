# Handoff: integrations and the Claude Code spike on Windows

- Date and time, with time zone: 2027-01-01, 02:46 IST
- Developer role: Developer 2, phase zero worker A
- Branch and starting commit: backend-phase-zero. The work began at a371990 and was finished with 8e3a3a4 checked out. The worker made no commit. The manager commits these files.
- Version tag, if one was made: none

## Completed work

Drafts of documents 02 (feasibility matrix) and 03 (mechanisms and recommended MCP, skill, hook and SDK architecture), and a labelled spike with real Claude Code sessions on Windows.

## Files created, modified or removed

Created docs/assessment/02-integration-feasibility.md, docs/assessment/03-integration-mechanisms.md, the folder integrations/spikes/claude-code-windows/ and this note. The spike was first written in spikes/, which belongs to Developer 1, and was moved before anything was committed. No file of Developer 1 was changed.

## Architectural decisions, and why

These are proposals until Developer 2 approves them.

- Hooks and telemetry for sessions the user opens. The Agent SDK later, for sessions we start. No MCP server or skill in the first release, because neither can see a session.
- Timeout holds the next tool call, and the connector refuses before the hook's limit.
- A second command hook, on Stop, waits for messages. We found nothing else that is documented, stable and able to reach an idle session.
- Dismiss is two operations, disconnect and cancel.
- Cursor is named "Grok Build (formerly Cursor)", because its documentation has moved.

## API, event and schema changes

None made. Three requests to document 05: turn.ended must be able to come from the connector, because no Stop event follows when our refusal ends a turn; `claude agents --json` reads busy during a hold, so it must not clear the held state; and an interrupted turn ends with an Interrupt event.

One request to document 10: change the rule for the hook token from "permits sending events and nothing else" to "may send events and collect answers for one named session, and may never create a command, release a hold or read history". Hook answers carry messages, so the present wording cannot be met.

Two requests to document 04: list the Stop waiter as a second command hook, and add the route through it to the command path.

## Dependencies introduced or modified

None. The spike uses Node's own library and the installed Claude Code.

## Tests performed and their real results

The spike started nine short sessions, one more than planned, with the Haiku model. The saved evidence covers six of them. Of 24 checks, 23 passed. The failure is that a stopped background session was still listed as done about two seconds later, where the documentation says stopped. Two first runs had failing checks and were repeated after a fix. The README explains both. After the last run the folder was moved and the redaction of short session identifiers was added, and only the syntax was checked again.

Not tested: a terminal window with a person at it, holds over 90 seconds, a waiter left open for long, the Agent SDK package itself, a plugin installation, channels, the message socket, mods, Codex on Windows, Grok Build and ChatGPT.

## Known issues and pending work

- We do not know whether a plugin's stored secret can reach the header of an HTTP hook. If it cannot, the hook token is stored as plain text in the user's settings.
- The waiter holds a user's own `claude -p` runs open. Until a dependable way to recognise them is found, it should be a separate choice.
- Grok Build also reads Claude Code's hook files, so its sessions could arrive labelled as Claude Code.
- Installing token counting must not replace a user's existing telemetry settings.

## Expected impact on the other developer

These are requirements for the web client. How to meet them is Developer 1's decision.

- A command must not be presented as delivered before the backend confirms it. The wait can be long for an idle session.
- Each agent comes with a list of supported interactions. The others must be hidden or explained.
- Disconnect and cancel must be distinguishable, and the user must be told that a disconnected agent carries on working.
- A timeout has two steps, requested and holding, because the agent may finish its present step first.

## Actions required from the other session manager

Please confirm that the web client can meet the four requirements above.

## Decisions for Developer 2

1. When a hold reaches its limit, we recommend that the connector refuses the call, and that a failure of the connector itself lets the agent work. Is that right?
2. Is the waiter on by default? We recommend a separate choice until the scripts problem is solved.
3. May the installer add telemetry settings to the user's Claude Code settings, with consent? Without them there is no token use for sessions we did not start.
4. Is a plain-text hook token with limited rights acceptable if the plugin store does not work?
5. May Codex be updated on the development computer, so that its hooks can be tested on Windows?
6. Do Agent SDK sessions wait for the second release? They need the user's API key.

## Upcoming work that may affect shared components

Three small spikes are proposed before the connector is built: the token in a plugin, the waiter in scripts, and a session with a person at the keyboard.

## Manager's note, 02:47 IST

Checked and accepted. The three requests to documents 04 and 10 were carried out in the same commit. The requests to document 05 have gone to its writer.
