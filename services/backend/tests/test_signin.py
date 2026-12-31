"""Browser sign-in: a one-time link, a strict cookie, and exact Host and Origin checks."""

from puppet_backend.signin import CODE_SECONDS, SESSION_SECONDS

from conftest import ORIGIN


def test_a_link_signs_the_browser_in(client, sign_in, two_tenants):
    r = sign_in(client, two_tenants[0])
    assert (r.status_code, r.headers["location"]) == (303, "/")
    me = client.get("/api/v1/me")
    assert me.json() == {"user": "User A", "tenant": "Tenant A", "role": "owner"}


def test_the_cookie_is_strict_and_hidden_from_scripts(client, sign_in, two_tenants):
    cookie = sign_in(client, two_tenants[0]).headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/" in cookie


def test_a_link_works_once(client, new_client, signin, two_tenants):
    code = signin.new_code(two_tenants[0].tenant_id, two_tenants[0].user_id)
    assert client.get("/signin", params={"code": code}).status_code == 303
    assert new_client().get("/signin", params={"code": code}).status_code == 403


def test_a_link_expires(client, signin, clock, two_tenants):
    code = signin.new_code(two_tenants[0].tenant_id, two_tenants[0].user_id)
    clock.now += CODE_SECONDS + 1
    assert client.get("/signin", params={"code": code}).status_code == 403


def test_a_session_ends_after_twelve_hours(client, sign_in, clock, two_tenants):
    sign_in(client, two_tenants[0])
    assert SESSION_SECONDS == 12 * 60 * 60
    clock.now += SESSION_SECONDS + 1
    assert client.get("/api/v1/me").status_code == 401


def test_signing_out_ends_the_session_even_if_the_cookie_is_kept(client, sign_in, two_tenants):
    sign_in(client, two_tenants[0])
    kept = client.cookies["puppet_session"]
    assert client.post("/api/v1/sign-out", headers={"origin": ORIGIN}).status_code == 204
    assert client.get("/api/v1/me", headers={"cookie": f"puppet_session={kept}"}).status_code == 401


def test_without_signing_in_nothing_is_shown(client):
    assert client.get("/api/v1/me").status_code == 401
    assert client.get("/api/v1/connectors").status_code == 401


def test_a_request_from_another_website_is_refused(client, sign_in, two_tenants):
    sign_in(client, two_tenants[0])
    for origin in ("https://evil.example", "null", ORIGIN + ".evil.example", "http://127.0.0.1:9999"):
        assert client.get("/api/v1/me", headers={"origin": origin}).status_code == 403, origin


def test_a_change_without_an_origin_is_refused(client, sign_in, two_tenants):
    sign_in(client, two_tenants[0])
    assert client.post("/api/v1/connectors", json={"label": "x"}).status_code == 403


def test_another_host_name_is_refused(client):
    """Stops a web page whose name has been pointed at 127.0.0.1."""
    assert client.get("/health", headers={"host": "evil.example:8765"}).status_code == 403


def test_a_removed_member_loses_access_at_once(client, sign_in, admin, two_tenants):
    a = two_tenants[0]
    sign_in(client, a)
    admin.execute("delete from memberships where tenant_id = %s", [a.tenant_id])
    assert client.get("/api/v1/me").status_code == 401
