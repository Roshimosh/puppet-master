import hashlib
import json
import secrets
import socket
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg_pool import ConnectionPool

from puppet_backend.app import create_app
from puppet_backend.cluster import Cluster
from puppet_backend.contract import parse_link_reply, parse_update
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


STREAM = "5c1d7e90-0000-4000-8000-00000000000a"
AGENT = "a9e10000-0000-4000-8000-000000000001"
REPORTS = {"approvals": True, "usage": True, "helpers": True, "checks": True, "steps": False, "wake": False}


def now_text(seconds=0):
    return (datetime.now(timezone.utc) + timedelta(seconds=seconds)).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def message(kind, sequence=None, payload=None, **fields):
    """One message from a connector, as the contract wants it."""
    m = {"schema_version": "1.0", "event_id": str(uuid.uuid4()), "type": kind, "stream_id": STREAM, "occurred_at": now_text(),
         "time_source": "connector", "evidence": "observed", "source": {"mechanism": "hook", "name": "test"}, "synthetic": False,
         "payload": payload or {}}
    if sequence is not None:
        m |= {"sequence": sequence, "agent_id": AGENT}
    return {k: v for k, v in (m | fields).items() if v is not None}


def connected(last=0, first=1, version="0.1.0", **fields):
    return message("connector.connected", payload={"connector_version": version, "first_sequence": first, "last_sequence": last}, **fields)


def registered(sequence=1, name="Shop", reports=REPORTS, **fields):
    return message("agent.registered", sequence, {"name": name, "project_ref": "k1:77ab", "reports": reports}, platform="claude_code", **fields)


def turn_started(sequence, **fields):
    return message("turn.started", sequence, {"trigger": "prompt"}, session_id="s1", **fields)


class Link:
    """A connector's end of the link."""

    def __init__(self, ws):
        self.ws = ws

    def send(self, *messages):
        for m in messages:
            self.ws.send_text(m if isinstance(m, str) else json.dumps(m))

    def reply(self):
        text = self.ws.receive_text()
        parse_link_reply(text)  # every answer must follow the contract
        m = json.loads(text)
        return m["type"], m["payload"]

    def confirmed(self, sequence):
        assert self.reply() == ("events.confirmed", {"sequence": sequence})


@pytest.fixture
def new_token(admin):
    def make(who, synthetic=False):
        token = secrets.token_urlsafe(32)
        admin.execute("insert into connectors (tenant_id, label, token_hash, synthetic) values (%s, 'test', %s, %s)",
                      [who.tenant_id, hashlib.sha256(token.encode()).digest(), synthetic])
        return token
    return make


@pytest.fixture
def link(new_client):
    """link(token) connects. With a first message it also checks that the connection is accepted."""
    @contextmanager
    def connect(token, first=None, confirmed=0, **headers):
        with new_client().websocket_connect("/api/v1/connector/link", headers={"authorization": f"Bearer {token}", "host": ORIGIN[7:]} | headers) as ws:
            made = Link(ws)
            if first is not None:
                made.send(first)
                assert made.reply() == ("connection.accepted", {"confirmed_sequence": confirmed, "heartbeat_ms": 5000})
            yield made
    return connect


@pytest.fixture
def agent(link, new_token, two_tenants):
    """agent(...) sends events for an agent whose connector can carry commands. It is working when nothing else is given."""
    token, sent = new_token(two_tenants[0]), []

    def send(*events, version="0.2.0"):
        first = connected(last=len(sent), version=version)
        with link(token, first, confirmed=len(sent)) as ws:
            ws.send(*events)
            sent.extend(events)
            while (r := ws.reply()) != ("events.confirmed", {"sequence": len(sent)}):
                assert r[0] != "event.rejected", r
    return send


@pytest.fixture
def ask(client, sign_in, two_tenants):
    sign_in(client, two_tenants[0])

    def ask(kind, payload=None, client=client, http=None, request="command.send", **fields):
        body = {"command_id": str(uuid.uuid4()), "type": kind, "agent_id": AGENT, "session_id": "s1", "payload": payload or {}} if request == "command.send" else {}
        r = client.post("/api/v1/commands", content=json.dumps({"schema_version": "1.0", "type": request, "payload": body | fields}), headers={"origin": ORIGIN})
        m = r.json()
        parse_update(json.dumps(m | {"rev": 1, "sent_at": now_text(), "synthetic": False}))  # must follow the contract
        assert (r.status_code == 200) == (m["type"] in ("command.updated", "agent.state_changed")) and http in (None, r.status_code)
        return m["payload"]
    return ask
