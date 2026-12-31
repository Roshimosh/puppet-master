"""The contract in document 05, the code that enforces it and the files in contracts/ must say the same."""

import json
import re
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from puppet_backend.contract import COMMANDS, LINK_TYPES, PAYLOADS, REASONS, parse_event, parse_link_reply, parse_request, parse_update

ROOT = Path(__file__).parents[3]
DOC = (ROOT / "docs/assessment/05-event-schema-and-state-machine.md").read_text(encoding="utf-8")
DOC_06 = (ROOT / "docs/assessment/06-command-and-feedback-delivery.md").read_text(encoding="utf-8")
sys.path.insert(0, str(ROOT / "services/tools"))


def example(name):
    return json.loads((ROOT / "contracts/examples" / name).read_text(encoding="utf-8"))


def event(n=4, **changes):
    e = {**example("events.json")[n], **changes}
    return json.dumps({k: v for k, v in e.items() if v != "REMOVE"})


def test_the_code_has_exactly_the_event_types_and_fields_of_the_document():
    table = DOC.split("## 6. Raw event types")[1].split("### Where they come from")[0]
    documented = {}
    for kind, field, need in re.findall(r"^\| ([a-z_]+\.[a-z_]+|heartbeat) \| (\S+) \| \S+ \| (\S+) \|", table, re.M):
        documented.setdefault(kind, {})
        if field != "-":
            documented[kind][field] = need
    # The document says in one row that the two after it have no fields, or lists them itself.
    in_code = {kind: {name: "null" if type(None) in getattr(f.annotation, "__args__", ()) else "yes"
                      for name, f in model.model_fields.items()} for kind, model in PAYLOADS.items()}
    assert in_code == documented
    assert all(f.is_required() for model in PAYLOADS.values() for f in model.model_fields.values())


def test_every_example_event_is_accepted():
    for e in example("events.json"):
        assert parse_event(json.dumps(e)).type == e["type"]


def test_every_example_reply_and_update_is_accepted():
    for m in example("link-replies.json"):
        assert parse_link_reply(json.dumps(m)).type == m["type"]
    changed = next(u for u in example("updates.json") if u["type"] == "agent.state_changed")
    assert parse_update(json.dumps(changed)).payload.state == "waiting"


@pytest.mark.parametrize("changes", [
    {"tenant_id": "0b6f0a51-0000-4000-8000-000000000001"},
    {"type": "tool.guessed"},
    {"agent_id": "REMOVE"},
    {"sequence": "REMOVE"},
    {"sequence": 0},
    {"sequence": "4"},
    {"sequence": 2**60},
    {"schema_version": "2.0"},
    {"occurred_at": "2027-13-05T09:00:14.300Z"},
    {"occurred_at": "2027-01-05T09:00:14.300+05:30"},
    {"session_id": "s\u0000"},
    {"session_id": "s" * 201},
    {"synthetic": False},  # it still has a synthetic_run_id
    {"source": {"mechanism": "guess", "name": "x"}},
], ids=str)
def test_an_event_outside_the_contract_is_refused(changes):
    with pytest.raises(ValidationError):
        parse_event(event(**changes))


def test_a_prompt_in_the_payload_is_refused():
    payload = {**example("events.json")[4]["payload"], "prompt": "secret words"}
    with pytest.raises(ValidationError):
        parse_event(event(payload=payload))


def test_a_link_message_has_no_sequence_and_no_agent():
    assert LINK_TYPES == {"connector.connected", "heartbeat", "connector.disconnected"}
    for extra in ({"sequence": 1}, {"agent_id": "a9e10000-0000-4000-8000-000000000001"}):
        with pytest.raises(ValidationError):
            parse_event(event(0, **extra))


PARSERS = {"browser to backend": parse_request, "backend to browser": parse_update, "backend to connector": parse_link_reply, "connector to backend": parse_event}


def test_every_example_message_about_a_command_is_accepted():
    for step in example("command-messages.json"):
        assert PARSERS[step["direction"]](json.dumps(step["message"])).type == step["message"]["type"]


def send(**changes):
    """A command.send from the browser. The payloads are the second list of examples in document 06."""
    return json.dumps({"schema_version": "1.0", "type": "command.send", "payload": changes})


REQUESTS = json.loads(re.findall(r"```json\n(.*?)```", DOC_06, re.S)[1])


def test_the_code_has_the_commands_and_reasons_of_document_06():
    for r in REQUESTS:
        assert parse_request(send(**r)).payload.type == r["type"]
    assert set(COMMANDS) == {r["type"] for r in REQUESTS} | {"feedback.corrective"}
    listed = DOC_06.split("The reasons are ")[1].split(". The first two")[0].replace(" and ", " ").replace(",", "").split()
    assert set(REASONS) == set(listed)


@pytest.mark.parametrize("changes", [
    {"tenant_id": "x"}, {"type": "guess"}, {"command_id": "1"}, {"agent_id": None}, {"payload": {"text": "", "remember": False}},
    {"payload": {"text": "x" * 2001, "remember": False}}, {"payload": {"text": "a\0", "remember": False}}, {"payload": {"text": "x"}},
    {"payload": {"text": "x", "remember": False, "gesture": "bat"}}, {"session_id": ""},
], ids=str)
def test_a_command_outside_the_contract_is_refused(changes):
    with pytest.raises(ValidationError):
        parse_request(send(**REQUESTS[2] | changes))


@pytest.mark.parametrize("gesture,fine", [("gold_star", True), ("a" * 32, True), ("a" * 33, False), ("Bat", False), ("", False), (None, False)])
def test_a_gesture_is_a_short_word_that_nobody_interprets(gesture, fine):
    request = send(**REQUESTS[0] | {"payload": REQUESTS[0]["payload"] | {"gesture": gesture}})
    if fine:
        parse_request(request)
    else:
        with pytest.raises(ValidationError):
            parse_request(request)


def test_the_files_in_contracts_are_up_to_date():
    import write_contracts

    for name, text in write_contracts.files().items():
        path = ROOT / "contracts" / name
        assert path.exists() and path.read_text(encoding="utf-8") == text, f"run services/tools/write_contracts.py: {name}"
