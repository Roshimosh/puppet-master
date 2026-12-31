# Puppet Master connector

Shows Claude Code sessions in Puppet Master. This version only observes: it answers every hook with "no opinion", and holds, messages and other commands come in phase B2. When it is not running, or fails, the agent carries on as usual.

It sends the kind of each event, tool names, known program names such as "git push", paths inside the shared folder, host names, numbers and keyed fingerprints. It never sends or stores prompts, replies, file contents, commands or their output. docs/assessment/10 has the full list.

It needs [uv](https://docs.astral.sh/uv/) and a running backend (services/backend).

1. Register a connector in the backend. It shows the token once: POST /api/v1/connectors.
2. `uv run python -m puppet_connector setup` asks for that token.
3. `uv run python -m puppet_connector share FOLDER --name NAME` agrees to share the sessions in one folder. Sessions anywhere else are ignored.
4. `uv run python -m puppet_connector settings > hooks.json` writes the hooks. Nothing changes your own settings: pass the file with `claude --settings hooks.json`.
5. `uv run python -m puppet_connector token` prints the value that PUPPET_HOOK_TOKEN must have in the environment of Claude Code.
6. `uv run python -m puppet_connector run`

| Setting | Default |
|---|---|
| PUPPET_HOOK_PORT | 8766 |
| PUPPET_CONNECTOR_DATA | .data/ in this folder. Delete it to start again. |

Tests: `uv run pytest`. They start the backend and a real PostgreSQL in temporary folders.

`uv run python tools/real_session.py normal` and `killed` each run one short real session on the cheapest model in a throwaway folder. They use your Claude plan, and your own settings are neither read nor changed.
