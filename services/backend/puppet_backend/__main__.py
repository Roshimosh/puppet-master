"""Starts the backend on this computer:  uv run python -m puppet_backend"""

import os
import signal
import sys
from pathlib import Path

import psycopg
import uvicorn
from fastapi import FastAPI
from psycopg_pool import ConnectionPool

from .app import create_app
from .cluster import Cluster
from .migrate import migrate
from .signin import SignIn, Who

PORT = int(os.environ.get("PUPPET_PORT", 8765))
DB_PORT = int(os.environ.get("PUPPET_DB_PORT", 54329))
TEST_MODE = os.environ.get("PUPPET_TEST_MODE") == "1"  # lets connectors with synthetic data in
DATA = Path(os.environ.get("PUPPET_DATA", Path(__file__).parents[1] / ".data"))


def local_owner(admin_dsn: str) -> Who:
    """The one user of a local installation. Created on the first start."""
    with psycopg.connect(admin_dsn) as conn:
        conn.execute("select pg_advisory_xact_lock(4712)")
        row = conn.execute("select tenant_id, user_id from memberships where role = 'owner' limit 1").fetchone()
        if row is None:
            row = conn.execute(
                "with t as (insert into tenants (name) values ('My classroom') returning tenant_id),"
                " u as (insert into users (display_name) values ('Owner') returning user_id)"
                " insert into memberships (tenant_id, user_id, role) select tenant_id, user_id, 'owner' from t, u"
                " returning tenant_id, user_id"
            ).fetchone()
    return Who(*row)


def server(app: FastAPI, port: int) -> uvicorn.Server:
    # No access log, because it would record the sign-in code. Larger messages end the connection before they are read into memory.
    return uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, access_log=False, server_header=False,
                                         ws="websockets-sansio", ws_max_size=1024 * 1024))


def main() -> None:
    # uvicorn repeats the stop signal after it has shut down. A normal exit lets the database be stopped too.
    for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        if number := getattr(signal, name, None):
            signal.signal(number, lambda *_: sys.exit(0))
    cluster = Cluster(DATA / "postgres", DB_PORT)
    cluster.start()
    try:
        migrate(cluster.admin_dsn, cluster.app_password)
        signin, origin = SignIn(), f"http://127.0.0.1:{PORT}"
        with ConnectionPool(cluster.app_dsn, min_size=1, max_size=5, open=True) as pool:
            code = signin.new_code(*local_owner(cluster.admin_dsn))
            # ponytail: a new link needs a restart. Add a command for it when somebody stays signed in for 12 hours.
            print(f"Sign in within 5 minutes: {origin}/signin?code={code}", flush=True)
            server(create_app(pool, origin, signin, TEST_MODE), PORT).run()
    finally:
        cluster.stop()


if __name__ == "__main__":
    main()
