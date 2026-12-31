"""The link through a real server and a real socket, because the test client skips both."""

import json
import threading
import time

import pytest
from conftest import connected, free_port, registered
from websockets.sync.client import connect

from puppet_backend.__main__ import server
from puppet_backend.app import create_app


@pytest.fixture
def port(pool, signin):
    port = free_port()
    s = server(create_app(pool, f"http://127.0.0.1:{port}", signin), port)
    thread = threading.Thread(target=s.run)
    thread.start()
    while not s.started:
        time.sleep(0.02)
    yield port
    s.should_exit = True
    thread.join()


def test_a_connector_over_a_real_socket(port, new_token, two_tenants):
    headers = {"authorization": f"Bearer {new_token(two_tenants[0])}"}
    with connect(f"ws://127.0.0.1:{port}/api/v1/connector/link", additional_headers=headers) as ws:
        ws.send(json.dumps(connected()))
        assert json.loads(ws.recv())["type"] == "connection.accepted"
        ws.send("x" * 100_000)
        assert json.loads(ws.recv())["payload"]["code"] == "too_large"
        ws.send(json.dumps(registered(1)))
        assert json.loads(ws.recv())["type"] == "events.confirmed"
