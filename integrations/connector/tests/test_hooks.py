"""The address that Claude Code's hooks call. It must answer at once, whatever happens behind it."""

import http.client
import json
import logging
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest
from conftest import hook

from puppet_connector import hooks

TOKEN = "t" * 43
FORWARD = Path(hooks.__file__).with_name("forward.py")


@pytest.fixture
def got():
    return []


@pytest.fixture
def server(got):
    s = hooks.Server(0, TOKEN, lambda body, at: got.append(body))
    s.start()
    yield s
    s.stop()


def post(server, body, token=TOKEN, path="/hook", host=None, length=None):
    c = http.client.HTTPConnection("127.0.0.1", server.port, timeout=5)
    c.putrequest("POST", path, skip_host=True)
    c.putheader("Host", host or f"127.0.0.1:{server.port}")
    c.putheader("Authorization", f"Bearer {token}")
    c.putheader("Content-Length", str(len(body) if length is None else length))
    c.endheaders()
    c.send(body)
    r = c.getresponse()
    answer = r.status, r.read()
    c.close()
    return answer


def settle(server):
    server.jobs.join()


def test_a_hook_is_answered_without_a_decision_and_passed_on(server, got):
    assert post(server, json.dumps(hook("Stop")).encode()) == (200, b"{}")
    settle(server)
    assert got == [hook("Stop")]


def test_strangers_are_refused(server, got):
    assert post(server, b"{}", token="wrong")[0] == 401
    assert post(server, b"{}", host="evil.example")[0] == 401
    assert post(server, b"{}", path="/other")[0] == 401
    settle(server)
    assert got == []


def test_what_cannot_be_read_is_answered_too(server, got, caplog):
    for body in (b"not json hunter2", b"\xff\xfe", b"[" * 100_000):
        assert post(server, body) == (200, b"{}")
    assert post(server, b"", length=hooks.MAX_BODY + 1) == (200, b"{}")
    settle(server)
    assert got == [] and "hunter2" not in caplog.text


def test_a_failure_behind_it_does_not_reach_the_agent_or_the_log(caplog):
    def fail(body, at):
        raise ValueError("hunter2")
    s = hooks.Server(0, TOKEN, fail)
    s.start()
    with caplog.at_level(logging.DEBUG):
        assert post(s, b'{"a": "hunter2"}') == (200, b"{}")
        settle(s)
        assert post(s, b"{}") == (200, b"{}")  # it goes on
        settle(s)
    s.stop()
    assert "ValueError" in caplog.text and "hunter2" not in caplog.text


def test_a_slow_worker_does_not_slow_the_agent():
    release = threading.Event()
    s = hooks.Server(0, TOKEN, lambda body, at: release.wait(10), max_jobs=2)
    s.start()
    started = time.monotonic()
    for _ in range(10):  # more than fit
        assert post(s, b"{}") == (200, b"{}")
    assert time.monotonic() - started < 2 and s.dropped >= 7
    release.set()
    s.stop()


def forward(port, body, token=TOKEN):
    return subprocess.run([sys._base_executable, "-I", "-S", str(FORWARD), str(port)], input=body, capture_output=True, timeout=10,
                          env={**os.environ, "PUPPET_HOOK_TOKEN": token})


def test_the_command_hook_passes_the_start_on(server, got):
    r = forward(server.port, json.dumps(hook("SessionStart")).encode())
    settle(server)
    assert (r.returncode, r.stdout, r.stderr, got) == (0, b"", b"", [hook("SessionStart")])


def test_the_command_hook_is_silent_when_nobody_listens():
    r = forward(9, b"{}")
    assert (r.returncode, r.stdout, r.stderr) == (0, b"", b"")


def test_only_the_hook_that_can_hold_a_call_waits_long():
    settings = hooks.settings(8766)
    assert "onFailure" not in json.dumps(settings) and TOKEN not in json.dumps(settings)
    for event, entries in settings["hooks"].items():
        [h] = entries[0]["hooks"]
        assert h["type"] == ("command" if event == "SessionStart" else "http") 
        if event == "PreToolUse":
            assert (h["url"], h["timeout"]) == ("http://127.0.0.1:8766/hold", 600)
        else:
            assert h["timeout"] <= 5 and not h.get("url", "").endswith("/hold")
        assert h["type"] == "http" or h["args"][-1] == "8766"
