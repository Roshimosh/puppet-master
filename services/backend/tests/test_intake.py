"""The connector's link: sections 5, 7 and 9 of document 05."""

import json

import pytest
from conftest import AGENT, connected, message, registered, turn_started
from starlette.websockets import WebSocketDisconnect

from puppet_backend import intake


def stored(admin, tenant=None):
    return [r[0] for r in admin.execute("select type from events where %s::uuid is null or tenant_id = %s order by sequence",
                                        [tenant, tenant])]


def refused(ws, code):
    assert ws.reply() == ("connection.refused", {"code": code})
    with pytest.raises(WebSocketDisconnect):
        ws.ws.receive_text()


def rejected(ws, code, sequence, field=None):
    kind, payload = ws.reply()
    assert (kind, payload["code"], payload["sequence"], payload["field"]) == ("event.rejected", code, sequence, field)
    return payload


def test_events_are_stored_and_confirmed_for_the_credentials_tenant(link, new_token, admin, two_tenants):
    a, b = two_tenants
    with link(new_token(a), connected()) as ws:
        ws.send(registered(1), turn_started(2))
        ws.confirmed(1)
        ws.confirmed(2)
    assert stored(admin, a.tenant_id) == ["agent.registered", "turn.started"]
    assert stored(admin, b.tenant_id) == []


def test_a_wrong_or_revoked_credential_is_refused(link, new_token, admin, two_tenants):
    with link("wrong") as ws:
        refused(ws, "not_allowed")
    token = new_token(two_tenants[0])
    admin.execute("update connectors set status = 'revoked'")
    with link(token) as ws:
        refused(ws, "revoked")


def test_a_credential_revoked_during_a_connection_ends_it(link, new_token, admin, two_tenants):
    with link(new_token(two_tenants[0]), connected()) as ws:
        ws.send(registered(1))
        ws.confirmed(1)
        admin.execute("update connectors set status = 'revoked'")
        ws.send(turn_started(2))
        refused(ws, "revoked")
    assert stored(admin) == ["agent.registered"]


def test_a_page_of_another_website_cannot_open_the_link(link, new_token, two_tenants):
    for headers in ({"origin": "http://evil.example"}, {"host": "evil.example"}):
        with pytest.raises(WebSocketDisconnect):
            with link(new_token(two_tenants[0]), **headers):
                pass


def test_synthetic_data_needs_test_mode(link, new_token, two_tenants):
    with link(new_token(two_tenants[0], synthetic=True)) as ws:
        refused(ws, "test_mode_off")


def test_a_newer_contract_is_refused(link, new_token, two_tenants):
    with link(new_token(two_tenants[0])) as ws:
        ws.send(connected(schema_version="1.1"))
        refused(ws, "unsupported_version")


def test_nothing_is_accepted_before_the_first_message(link, new_token, admin, two_tenants):
    with link(new_token(two_tenants[0])) as ws:
        ws.send(registered(1))
        refused(ws, "not_allowed")
    assert stored(admin) == []


def test_a_repeated_event_is_stored_once(link, new_token, admin, two_tenants):
    token, events = new_token(two_tenants[0]), [registered(1), turn_started(2)]
    with link(token, connected()) as ws:
        ws.send(*events)
        ws.confirmed(1)
        ws.confirmed(2)
        ws.send(events[1])
        ws.confirmed(2)
    with link(token, connected(last=2), confirmed=2) as ws:  # the connector missed the confirmation and sends again
        ws.send(*events)
        ws.confirmed(2)
        ws.confirmed(2)
    assert stored(admin) == ["agent.registered", "turn.started"]


def test_events_out_of_order_are_applied_in_order(link, new_token, admin, two_tenants):
    with link(new_token(two_tenants[0]), connected()) as ws:
        ws.send(registered(1))
        ws.confirmed(1)
        ws.send(turn_started(4))
        assert ws.reply() == ("events.resend", {"from_sequence": 2, "to_sequence": 3})
        ws.send(message("context.compacted", 3, {"trigger": "manual"}), turn_started(2))
        ws.confirmed(4)
    assert stored(admin) == ["agent.registered", "turn.started", "context.compacted", "turn.started"]


def test_a_gap_that_is_not_filled_is_counted_as_lost(link, new_token, admin, two_tenants, monkeypatch):
    monkeypatch.setattr(intake, "GAP_SECONDS", 0.2)
    with link(new_token(two_tenants[0]), connected()) as ws:
        ws.send(registered(1))
        ws.confirmed(1)
        ws.send(turn_started(5))
        assert ws.reply() == ("events.resend", {"from_sequence": 2, "to_sequence": 4})
        ws.confirmed(5)
    assert stored(admin) == ["agent.registered", "turn.started"]
    assert admin.execute("select sequence, agent_id from event_gaps").fetchall() == [(4, None)]


def test_a_heartbeat_reveals_a_loss_at_the_end(link, new_token, two_tenants, monkeypatch):
    monkeypatch.setattr(intake, "GAP_SECONDS", 0.2)
    with link(new_token(two_tenants[0]), connected()) as ws:
        ws.send(registered(1))
        ws.confirmed(1)
        ws.send(message("heartbeat", payload={"last_sequence": 3}))
        assert ws.reply() == ("events.resend", {"from_sequence": 2, "to_sequence": 3})
        ws.confirmed(3)


def test_one_loss_event_covers_the_whole_gap(link, new_token, admin, two_tenants):
    with link(new_token(two_tenants[0]), connected()) as ws:
        ws.send(registered(1))
        ws.confirmed(1)
        ws.send(message("events.lost", 9, {"reason": "buffer_full", "first_lost_sequence": 2, "lost_count": 8}, agent_id=None), turn_started(10))
        ws.confirmed(9)
        ws.confirmed(10)
    assert admin.execute("select count(*) from event_gaps").fetchone()[0] == 0


def test_a_rejection_confirms_the_number_and_repeats_no_content(link, new_token, admin, two_tenants):
    with link(new_token(two_tenants[0]), connected()) as ws:
        bad = turn_started(2)
        bad["payload"]["prompt"] = "secret words"
        ws.send(registered(1), bad, message("tool.guessed", 3), turn_started(4) | {"occurred_at": "secret time"}, turn_started(5))
        ws.confirmed(1)
        first = rejected(ws, "unknown_field", 2, "payload.prompt")
        assert first["event_id"] == bad["event_id"] and "secret" not in json.dumps(first)
        ws.confirmed(2)
        rejected(ws, "unknown_type", 3, "type")
        ws.confirmed(3)
        assert "secret" not in json.dumps(rejected(ws, "invalid", 4, "occurred_at"))
        ws.confirmed(4)
        ws.confirmed(5)
    assert stored(admin) == ["agent.registered", "turn.started"]
    assert admin.execute("select sequence, agent_id::text from event_gaps order by 1").fetchall() == [(2, AGENT), (3, AGENT), (4, AGENT)]


def test_what_cannot_be_read_is_rejected_and_the_link_goes_on(link, new_token, two_tenants):
    with link(new_token(two_tenants[0]), connected()) as ws:
        for text, code in (("not json", "invalid"), ("[]", "invalid"), ("[" * 60000, "invalid"), ("x" * (64 * 1024 + 1), "too_large"),
                           ("é" * (32 * 1024 + 1), "too_large")):
            ws.send(text)
            rejected(ws, code, None)
        ws.ws.send_bytes(b"\x00\xff")
        rejected(ws, "invalid", None)
        ws.send(registered(1))
        ws.confirmed(1)


def test_an_event_for_an_unregistered_agent_creates_no_agent(link, new_token, admin, two_tenants):
    with link(new_token(two_tenants[0]), connected()) as ws:
        ws.send(turn_started(1))
        rejected(ws, "unknown_agent", 1, "agent_id")
        ws.confirmed(1)
    assert admin.execute("select count(*) from agents").fetchone()[0] == 0


def test_an_agent_belongs_to_the_connector_that_registered_it(link, new_token, admin, two_tenants):
    a, b = two_tenants
    with link(new_token(a), connected()) as ws:
        ws.send(registered(1))
        ws.confirmed(1)
    for who in (a, b):  # another connector of the same tenant, and one of the other tenant
        with link(new_token(who), connected()) as ws:
            ws.send(turn_started(1))
            rejected(ws, "unknown_agent", 1, "agent_id")
    with link(new_token(a), connected()) as ws:
        ws.send(registered(1, name="Stolen"))
        rejected(ws, "unknown_agent", 1, "agent_id")
    assert admin.execute("select name from agents").fetchall() == [("Shop",)]


def test_synthetic_must_match_the_credential(link, new_token, two_tenants):
    with link(new_token(two_tenants[0]), connected()) as ws:
        ws.send(registered(1, synthetic=True))
        rejected(ws, "synthetic_mismatch", 1, "synthetic")
    with link(new_token(two_tenants[0])) as ws:
        ws.send(connected(synthetic=True))
        refused(ws, "not_allowed")


def test_an_event_id_cannot_be_used_twice(link, new_token, two_tenants):
    first = registered(1)
    with link(new_token(two_tenants[0]), connected()) as ws:
        ws.send(first, turn_started(2, event_id=first["event_id"]))
        ws.confirmed(1)
        rejected(ws, "id_reused", 2, "event_id")
        ws.confirmed(2)


def test_an_event_of_another_stream_is_rejected(link, new_token, two_tenants):
    with link(new_token(two_tenants[0]), connected()) as ws:
        ws.send(registered(1, stream_id="5c1d7e90-0000-4000-8000-00000000000b"))
        rejected(ws, "invalid", None, "stream_id")


def test_a_new_name_replaces_the_old_one(link, new_token, admin, two_tenants):
    with link(new_token(two_tenants[0]), connected()) as ws:
        ws.send(registered(1), registered(2, name="Renamed"))
        ws.confirmed(1)
        ws.confirmed(2)
    assert admin.execute("select name from agents").fetchall() == [("Renamed",)]
