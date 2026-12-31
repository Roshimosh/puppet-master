"""Tests 1 and 3 of document 09, against a real database."""

import hashlib
import uuid

import psycopg
import pytest
from conftest import connected, registered, turn_started

from puppet_backend.db import tenant_tx


def test_a_tenant_sees_only_its_own_rows(pool, two_tenants, link, new_token):
    a, b = two_tenants
    for who in (a, b):
        with link(new_token(who), connected()) as ws:
            ws.send(registered(1), "x", turn_started(2, agent_id="a9e10000-0000-4000-8000-00000000000f"))
            for _ in range(4):
                ws.reply()
    for table in ("tenants", "memberships", "connectors", "agents", "streams", "events", "event_gaps"):
        with tenant_tx(pool, a.tenant_id) as conn:
            found = {r[0] for r in conn.execute(f"select tenant_id from {table}")}
        assert found == {a.tenant_id}, table
    with tenant_tx(pool, a.tenant_id) as conn:
        assert [r[0] for r in conn.execute("select user_id from users")] == [a.user_id]


def test_a_tenant_cannot_change_the_other_tenants_rows(pool, admin, two_tenants):
    a, b = two_tenants
    with tenant_tx(pool, a.tenant_id) as conn:
        changed = conn.execute("update connectors set label = 'stolen' where tenant_id = %s", [b.tenant_id]).rowcount
    assert changed == 0
    label = admin.execute("select label from connectors where tenant_id = %s", [b.tenant_id]).fetchone()[0]
    assert label == "desk"


def test_a_tenant_cannot_insert_rows_for_the_other_tenant(pool, two_tenants):
    a, b = two_tenants
    with pytest.raises(psycopg.errors.InsufficientPrivilege, match="row-level security"):
        with tenant_tx(pool, a.tenant_id) as conn:
            conn.execute("insert into connectors (tenant_id, label, token_hash) values (%s, 'x', %s)",
                         [b.tenant_id, hashlib.sha256(b"x").digest()])


def test_a_query_without_a_tenant_fails(pool, two_tenants):
    for _ in range(2):  # the second time, the connection has been used by a tenant before
        with pytest.raises(psycopg.Error):
            with pool.connection() as conn:
                conn.execute("select * from connectors").fetchall()
        with tenant_tx(pool, two_tenants[0].tenant_id) as conn:
            conn.execute("select 1")


def test_the_tenant_does_not_leak_to_the_next_user_of_a_connection(pool, two_tenants):
    with tenant_tx(pool, two_tenants[0].tenant_id) as conn:
        conn.execute("select 1")
    with pool.connection() as conn:
        assert conn.execute("select current_setting('app.tenant_id', true)").fetchone()[0] in (None, "")


def test_every_table_with_a_tenant_forces_row_security(admin):
    unsafe = admin.execute("""
        select c.relname from pg_class c join pg_attribute a on a.attrelid = c.oid
        where c.relkind in ('r', 'p') and a.attname = 'tenant_id' and not a.attisdropped
          and c.relnamespace = 'public'::regnamespace
          and not (c.relrowsecurity and c.relforcerowsecurity
                   and exists (select 1 from pg_policy p where p.polrelid = c.oid))""").fetchall()
    assert unsafe == []


def test_the_backend_role_cannot_read_token_hashes_of_another_tenant_through_the_lookup(pool, two_tenants):
    with pool.connection() as conn:
        assert conn.execute("select * from find_connector(%s)", [hashlib.sha256(b"guess").digest()]).fetchone() is None


def test_an_unknown_tenant_sees_nothing(pool, two_tenants):
    with tenant_tx(pool, uuid.uuid4()) as conn:
        assert conn.execute("select count(*) from connectors").fetchone()[0] == 0
