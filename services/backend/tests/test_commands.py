"""The record of a command (docs/assessment/06, section 2). The database itself keeps the rules."""

import json
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
import pytest
from conftest import AGENT, REPORTS

from puppet_backend import commands
from puppet_backend.contract import CommandView
from puppet_backend.db import tenant_tx

SCENARIOS = json.loads((Path(__file__).parents[3] / "contracts/examples/command-scenarios.json").read_text(encoding="utf-8"))
START = datetime(2027, 1, 5, 9, tzinfo=timezone.utc)


@pytest.fixture
def tenants(admin, two_tenants):
    """Both tenants have an agent with the same identifier."""
    for t in two_tenants:
        t.connector_id = admin.execute("select connector_id from connectors where tenant_id = %s", [t.tenant_id]).fetchone()[0]
        admin.execute("insert into agents values (%s, %s, %s, 'Shop', 'claude_code', 'k1:x', %s, now())",
                      [t.tenant_id, AGENT, t.connector_id, json.dumps(REPORTS)])
    return two_tenants


def record(conn, who, kind="message.send", expires=600, at=START, outcome=None, reason=None, command_id=None):
    command_id = command_id or uuid.uuid4()
    commands.insert(conn, who.tenant_id, who.user_id, command_id, uuid.UUID(AGENT), "s1", kind, {"text": "x", "remember": False}, at,
                    expires and at + timedelta(seconds=expires), outcome, reason)
    return command_id


def look(conn, command_id):
    view = commands.view(conn, command_id)
    CommandView.model_validate_json(view.model_dump_json())
    return view


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda s: s["name"])
def test_the_scenarios_of_document_06(pool, tenants, scenario):
    command_id = None
    for step in scenario["steps"]:
        at = START + timedelta(seconds=step["at"])
        with tenant_tx(pool, tenants[0].tenant_id) as conn:  # each step is a transaction of its own, as in reality
            if step["event"] == "recorded":
                outcome = None if scenario.get("supported", True) else ("unsupported", "not_supported")
                command_id = record(conn, tenants[0], scenario["type"], scenario["expires"], at, outcome, step.get("reason"))
            elif step["event"] == "saved":
                commands.finish(conn, command_id, "succeeded", None, at)
            elif step["event"] != "clock":
                payload = {"status": step.get("status"), "reason": step.get("reason"), "confirmed_by": "connector"}
                commands.apply(conn, str(command_id), uuid.UUID(AGENT), step["event"], payload, at, at)
            commands.expire(conn, at)
            view = look(conn, command_id)
        assert [view.status, view.reason, view.outcome_known] == step["expect"], step
        assert view.late_result == step.get("late_result")


def test_the_times_of_a_command_are_kept(pool, tenants):
    with tenant_tx(pool, tenants[0].tenant_id) as conn:
        c = record(conn, tenants[0])
        for n, kind in enumerate(("command.acknowledged", "command.handed_over", "command.finished"), 1):
            commands.apply(conn, str(c), uuid.UUID(AGENT), kind, {"status": "succeeded", "reason": None, "confirmed_by": "platform"},
                           START + timedelta(seconds=n), START + timedelta(seconds=n))
        v = look(conn, c)
    assert (v.acknowledged_at[17:19], v.handed_over_at[17:19], v.delivered_at[17:19], v.finished_at[17:19], v.confirmed_by) == ("01", "02", "03", "03", "platform")


def test_a_success_without_an_acknowledgement_is_flagged(pool, tenants, admin):
    with tenant_tx(pool, tenants[0].tenant_id) as conn:
        c = record(conn, tenants[0], "pause")
        commands.apply(conn, str(c), uuid.UUID(AGENT), "command.finished", {"status": "succeeded", "reason": None, "confirmed_by": "connector"}, START, START)
    assert admin.execute("select status, flagged from commands").fetchall() == [("pending", True)]


@pytest.mark.parametrize("command_id,agent_id", [("not a uuid", AGENT), (str(uuid.uuid4()), AGENT), (None, "a9e10000-0000-4000-8000-000000000009")])
def test_an_answer_that_belongs_to_nothing_changes_nothing(pool, tenants, command_id, agent_id):
    with tenant_tx(pool, tenants[0].tenant_id) as conn:
        c = record(conn, tenants[0])
        commands.apply(conn, command_id or str(c), uuid.UUID(agent_id), "command.acknowledged", {}, START, START)
        assert look(conn, c).status == "pending"


def test_a_reason_that_the_contract_does_not_have_becomes_a_connector_error(pool, tenants):
    with tenant_tx(pool, tenants[0].tenant_id) as conn:
        c = record(conn, tenants[0])
        commands.apply(conn, str(c), uuid.UUID(AGENT), "command.finished", {"status": "failed", "reason": "guess", "confirmed_by": "connector"}, START, START)
        assert look(conn, c).reason == "connector_error"


@pytest.mark.parametrize("before,change", [
    ("pending", "status = 'succeeded', finished_at = now()"),
    ("acknowledged", "status = 'pending'"),
    ("failed", "status = 'succeeded'"),
    ("timed_out", "status = 'acknowledged', finished_at = null"),
    ("timed_out", "outcome_known = true"),
    ("failed", "reason = 'expired'"),
    ("pending", "body = '{}'"),
    ("pending", "type = 'pause'"),
    ("pending", "agent_id = gen_random_uuid()"),
    ("pending", "status = 'failed'"),  # without the moment
    ("pending", "expires_at = null"),
])
def test_the_database_refuses_to_go_back(pool, tenants, before, change):
    with tenant_tx(pool, tenants[0].tenant_id) as conn:
        c = record(conn, tenants[0])
        if before == "acknowledged":
            commands.apply(conn, str(c), uuid.UUID(AGENT), "command.acknowledged", {}, START, START)
        elif before == "timed_out":
            commands.expire(conn, START + timedelta(hours=1))
        elif before != "pending":
            commands.finish(conn, c, before, "withdrawn", START)
        assert look(conn, c).status == before
        with pytest.raises(psycopg.errors.IntegrityError), conn.transaction():
            conn.execute(f"update commands set {change}")


def test_a_command_starts_as_pending(pool, tenants):
    with tenant_tx(pool, tenants[0].tenant_id) as conn, pytest.raises(psycopg.errors.IntegrityError):
        conn.execute("insert into commands (tenant_id, command_id, agent_id, type, body, issued_by, status, issued_at, expires_at, finished_at)"
                     " values (%s, gen_random_uuid(), %s, 'pause', '{}', %s, 'succeeded', now(), now(), now())", [tenants[0].tenant_id, AGENT, tenants[0].user_id])


def test_nobody_reaches_the_commands_of_another_tenant(pool, tenants):
    a, b = tenants
    with tenant_tx(pool, a.tenant_id) as conn:
        c = record(conn, a)
    with tenant_tx(pool, b.tenant_id) as conn:
        assert commands.view(conn, c) is None
        commands.apply(conn, str(c), uuid.UUID(AGENT), "command.acknowledged", {}, START, START)
        commands.expire(conn, START + timedelta(days=9))
        assert conn.execute("select count(*) from audit").fetchone()[0] == 0
        record(conn, b, command_id=c)  # the same identifier is free here
    with tenant_tx(pool, a.tenant_id) as conn:
        assert look(conn, c).status == "pending"


# The audit record


def test_every_command_leaves_a_chained_audit_row_without_its_text(pool, tenants):
    a = tenants[0]
    with tenant_tx(pool, a.tenant_id) as conn:
        c = record(conn, a)
        commands.finish(conn, c, "failed", "withdrawn", START)
        record(conn, a, "pause")
        rows = conn.execute("select audit_id, actor_kind, actor_id, action, target_kind, target_id, command_id, outcome, previous_hash, hash from audit order by audit_id").fetchall()
        assert '"x"' not in str(conn.execute("select row_to_json(a)::text from audit a").fetchall())
    user, agent = str(a.user_id), AGENT
    assert [r[:8] for r in rows] == [(1, "user", user, "message.send", "agent", agent, c, "recorded"), (2, "system", None, "message.send", "agent", agent, c, "failed"),
                                     (3, "user", user, "pause", "agent", agent, rows[2][6], "recorded")]
    assert [r[8] for r in rows] == [None, rows[0][9], rows[1][9]] and len({r[9] for r in rows}) == 3


@pytest.mark.parametrize("change", ["update audit set outcome = 'x'", "delete from audit", "truncate audit", "delete from commands"])
def test_the_backend_cannot_change_the_audit(pool, tenants, change):
    with tenant_tx(pool, tenants[0].tenant_id) as conn:
        record(conn, tenants[0])
        with pytest.raises(psycopg.errors.InsufficientPrivilege), conn.transaction():
            conn.execute(change)


def test_a_made_up_hash_is_replaced(pool, tenants, admin):
    a = tenants[0]
    with tenant_tx(pool, a.tenant_id) as conn:
        record(conn, a)
        conn.execute("insert into audit (tenant_id, audit_id, actor_kind, action, target_kind, outcome, hash, previous_hash) values (%s, 99, 'user', 'x', 'agent', 'rejected', 'x', 'y')",
                     [a.tenant_id])
    assert admin.execute("select a.audit_id, a.previous_hash = b.hash, length(a.hash) from audit a join audit b on b.audit_id = 1 where a.audit_id = 2").fetchall() == [(2, True, 32)]
