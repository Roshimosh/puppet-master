# Puppet Master backend

Runs on the user's own computer. It starts its own PostgreSQL in .data/, on a separate port, and never touches another database.

It needs [uv](https://docs.astral.sh/uv/), Python 3.12 or later and an installed PostgreSQL. If PostgreSQL is not found, set PUPPET_PG_BIN to its bin folder.

    uv sync
    uv run python -m puppet_backend

Open the link it prints within five minutes. It works once. Restart the backend for a new one. Ctrl+C stops the backend and its database.

Commands go to POST /api/v1/commands as the messages of contracts/requests.schema.json. GET /api/v1/agents/{agent_id}/commands lists them, the newest first.

    uv run pytest

The tests use a real PostgreSQL in a temporary folder.

| Setting | Default |
|---|---|
| PUPPET_PORT | 8765 |
| PUPPET_DB_PORT | 54329 |
| PUPPET_DATA | .data/ in this folder. Delete it to start again. |
| PUPPET_TEST_MODE | Off. 1 lets connectors with synthetic data in. |
