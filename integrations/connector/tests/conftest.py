import json
import os
from types import SimpleNamespace

import pytest

from puppet_backend.contract import parse_event
from puppet_connector.claude_code import ClaudeCode
from puppet_connector.store import Store

ROOT = os.path.abspath(os.sep + os.path.join("work", "Shop"))
KEY = b"k" * 32


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path / "queue.db")
    yield s
    s.close()


@pytest.fixture
def clock():
    return SimpleNamespace(now=1_800_000_000.0)


@pytest.fixture
def claude(store):
    store.share(ROOT, "Shop")
    return ClaudeCode(store, KEY)


def queued(store):
    """Everything in the queue. Each event must follow the contract."""
    found = []
    for sequence, body in store.after(0):
        event = json.loads(body)
        assert parse_event(body).sequence == sequence
        found.append(event)
    return found


def brief(store, skip=("agent.registered",)):
    return [e["type"] for e in queued(store) if e["type"] not in skip]


def hook(name, session="s1", **fields):
    return {"session_id": session, "transcript_path": "hunter2", "cwd": ROOT, "hook_event_name": name, "prompt_id": "p1", **fields}


def use(name, call="c1", tool="Bash", **fields):
    fields.setdefault("tool_input", {"command": "git push hunter2"})
    return hook(name, tool_name=tool, tool_use_id=call, **fields)
