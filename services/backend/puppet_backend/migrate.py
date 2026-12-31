"""Applies the numbered SQL files once each, in order."""

from pathlib import Path

import psycopg
from psycopg import sql

from .cluster import APP

MIGRATIONS = Path(__file__).parent / "migrations"


def migrate(admin_dsn: str, app_password: str) -> list[str]:
    applied = []
    with psycopg.connect(admin_dsn) as conn:  # one transaction: all of it, or nothing
        conn.execute("select pg_advisory_xact_lock(4711)")
        conn.execute("set local client_min_messages = warning")
        conn.execute("create table if not exists schema_migrations (name text primary key, applied_at timestamptz not null default now())")
        if not conn.execute("select 1 from pg_roles where rolname = %s", [APP]).fetchone():
            conn.execute(sql.SQL("create role {} login password {}").format(sql.Identifier(APP), sql.Literal(app_password)))
        done = {name for (name,) in conn.execute("select name from schema_migrations")}
        for file in sorted(MIGRATIONS.glob("*.sql")):
            if file.name not in done:
                conn.execute(file.read_text(encoding="utf-8"))
                conn.execute("insert into schema_migrations (name) values (%s)", [file.name])
                applied.append(file.name)
    return applied
