import hashlib
import secrets
import socket
from types import SimpleNamespace

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg_pool import ConnectionPool

from puppet_backend.app import create_app
from puppet_backend.cluster import Cluster
from puppet_backend.migrate import migrate
from puppet_backend.signin import SignIn

ORIGIN = "http://127.0.0.1:8765"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def cluster(tmp_path_factory):
    """A real PostgreSQL in a throwaway folder, away from any other database."""
    c = Cluster(tmp_path_factory.mktemp("pg") / "data", free_port())
    c.start()
    yield c
    c.stop()


@pytest.fixture(scope="session")
def pool(cluster):
    """Connects as the backend's ordinary role, never as the owner of the tables."""
    migrate(cluster.admin_dsn, cluster.app_password)
    with ConnectionPool(cluster.app_dsn, min_size=1, max_size=1, open=True) as p:  # one, so that reuse is tested
        yield p


@pytest.fixture
def admin(cluster, pool):
    with psycopg.connect(cluster.admin_dsn, autocommit=True) as conn:
        yield conn


@pytest.fixture
def two_tenants(admin):
    admin.execute("truncate tenants, users cascade")
    made = []
    for letter in "AB":
        tenant_id = admin.execute("insert into tenants (name) values (%s) returning tenant_id", [f"Tenant {letter}"]).fetchone()[0]
        user_id = admin.execute("insert into users (display_name) values (%s) returning user_id", [f"User {letter}"]).fetchone()[0]
        admin.execute("insert into memberships (tenant_id, user_id, role) values (%s, %s, 'owner')", [tenant_id, user_id])
        admin.execute("insert into connectors (tenant_id, label, token_hash) values (%s, 'desk', %s)",
                      [tenant_id, hashlib.sha256(secrets.token_bytes(32)).digest()])
        made.append(SimpleNamespace(tenant_id=tenant_id, user_id=user_id))
    return made


@pytest.fixture
def clock():
    return SimpleNamespace(now=1000.0)


@pytest.fixture
def signin(clock):
    return SignIn(clock=lambda: clock.now)


@pytest.fixture
def new_client(pool, signin):
    """Each call is a separate browser talking to the same backend."""
    app = create_app(pool, ORIGIN, signin)
    return lambda: TestClient(app, base_url=ORIGIN, follow_redirects=False)


@pytest.fixture
def client(new_client):
    return new_client()


@pytest.fixture
def sign_in(signin):
    return lambda client, who: client.get("/signin", params={"code": signin.new_code(who.tenant_id, who.user_id)})
