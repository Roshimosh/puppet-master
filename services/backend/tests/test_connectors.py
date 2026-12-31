"""Connector credentials: shown once, stored as a hash, revocable, and tied to one tenant."""

import hashlib

from conftest import ORIGIN

H = {"origin": ORIGIN}


def register(client, label="Work laptop"):
    return client.post("/api/v1/connectors", json={"label": label}, headers=H)


def bearer(token):
    return {"authorization": f"Bearer {token}"}


def test_a_new_connector_can_identify_itself(client, new_client, sign_in, two_tenants):
    sign_in(client, two_tenants[0])
    r = register(client)
    assert r.status_code == 201
    me = new_client().get("/api/v1/connector/self", headers=bearer(r.json()["token"]))
    assert me.json() == {"connector_id": r.json()["connector_id"], "status": "active"}


def test_only_a_hash_of_the_token_is_stored(client, sign_in, admin, two_tenants):
    sign_in(client, two_tenants[0])
    body = register(client).json()
    stored = admin.execute("select token_hash from connectors where connector_id = %s", [body["connector_id"]]).fetchone()[0]
    assert stored == hashlib.sha256(body["token"].encode()).digest()
    assert body["token"] not in client.get("/api/v1/connectors").text


def test_a_revoked_connector_is_refused(client, new_client, sign_in, two_tenants):
    sign_in(client, two_tenants[0])
    body = register(client).json()
    assert client.post(f"/api/v1/connectors/{body['connector_id']}/revoke", headers=H).status_code == 204
    assert new_client().get("/api/v1/connector/self", headers=bearer(body["token"])).status_code == 401


def test_a_wrong_or_missing_token_is_refused(client):
    for headers in ({}, bearer("wrong"), bearer(""), {"authorization": "Basic abc"}):
        assert client.get("/api/v1/connector/self", headers=headers).status_code == 401, headers


def test_a_connector_token_does_not_open_the_users_pages(client, new_client, sign_in, two_tenants):
    sign_in(client, two_tenants[0])
    token = register(client).json()["token"]
    assert new_client().get("/api/v1/connectors", headers=bearer(token)).status_code == 401


def test_one_tenant_cannot_see_or_revoke_anothers_connector(client, new_client, sign_in, two_tenants):
    a, b = two_tenants
    sign_in(client, a)
    mine = register(client).json()
    other = new_client()
    sign_in(other, b)
    assert mine["connector_id"] not in other.get("/api/v1/connectors").text
    assert other.post(f"/api/v1/connectors/{mine['connector_id']}/revoke", headers=H).status_code == 404
    assert new_client().get("/api/v1/connector/self", headers=bearer(mine["token"])).status_code == 200


def test_a_tenant_named_in_the_request_is_rejected(client, sign_in, two_tenants):
    a, b = two_tenants
    sign_in(client, a)
    r = client.post("/api/v1/connectors", json={"label": "x", "tenant_id": str(b.tenant_id)}, headers=H)
    assert r.status_code == 422


def test_labels_must_be_reasonable(client, sign_in, two_tenants):
    sign_in(client, two_tenants[0])
    for label in ("", "   ", "x" * 101):
        assert register(client, label).status_code == 422, repr(label)


def test_a_viewer_cannot_register_or_revoke(client, sign_in, admin, two_tenants):
    a = two_tenants[0]
    sign_in(client, a)
    connector_id = register(client).json()["connector_id"]
    admin.execute("update memberships set role = 'viewer' where tenant_id = %s", [a.tenant_id])
    assert register(client).status_code == 403
    assert client.post(f"/api/v1/connectors/{connector_id}/revoke", headers=H).status_code == 403
    assert client.get("/api/v1/connectors").status_code == 200
