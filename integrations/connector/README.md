# Puppet Master connector

Shows Claude Code sessions in Puppet Master and carries out what the user asks of them: pause and resume, messages and corrections, tasks, cancel and disconnect. Otherwise it answers every hook with "no opinion". When it is not running, or fails, the agent carries on as usual.

Commands take effect at the agent's next hook, so nothing interrupts a reply or a tool that is already running. A pause holds the next tool call for at most 9 minutes and then refuses that one call. Delivered means that the text was added to the agent's context, not that the agent follows it. A disconnected agent stays unshared until you run `share` for its folder again.

It sends the kind of each event, tool names, known program names such as "git push", paths inside the shared folder, host names, numbers and keyed fingerprints. It never sends or stores prompts, replies, file contents, commands or their output. docs/assessment/10 has the full list.

It needs [uv](https://docs.astral.sh/uv/) and a running backend (services/backend).

1. Register a connector in the backend. It shows the token once: POST /api/v1/connectors.
2. `uv run python -m puppet_connector setup` asks for that token.
3. `uv run python -m puppet_connector share FOLDER --name NAME` agrees to share the sessions in one folder. Sessions anywhere else are ignored.
4. `uv run python -m puppet_connector settings > hooks.json` writes the hooks. Nothing changes your own settings: pass the file with `claude --settings hooks.json`. A file written by version 0.1 has to be written again, because its hooks give up after 2 seconds and cannot hold a call.
5. `uv run python -m puppet_connector token` prints the value that PUPPET_HOOK_TOKEN must have in the environment of Claude Code.
6. `uv run python -m puppet_connector run`

| Setting | Default |
|---|---|
| PUPPET_HOOK_PORT | 8766 |
| PUPPET_CONNECTOR_DATA | .data/ in this folder. Delete it to start again. |
| PUPPET_HOLD_SECONDS | 540. The limit of a pause. A shorter one is for tests, and a longer one has no effect. |

Tests: `uv run pytest`. They start the backend and a real PostgreSQL in temporary folders.

`uv run python tools/real_session.py normal`, `killed`, `commands` and `lapsed` each run one short real session on the cheapest model in a throwaway folder. They use your Claude plan, and your own settings are neither read nor changed.
