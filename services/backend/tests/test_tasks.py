"""Homework: tasks that wait for each other, and when one counts as finished (docs/assessment/06, section 5)."""

import uuid

import psycopg
import pytest
from conftest import AGENT, message, registered, turn_started
from test_requests import IDLE, minutes, result

NOTHING_FOUND = {"exit_code": None, "result_digest": None, "changed_files": [], "duration_ms": None}
CHANGED = NOTHING_FOUND | {"changed_files": [{"path": "src/cart.py", "outside": False}]}


@pytest.fixture
def give(ask):
    def give(title="Fix it", after=(), check=None, **fields):
        return ask("task.assign", {"title": title, "text": "Do it well.", "check_kind": check, "depends_on": list(after)}, **{"session_id": None} | fields)
    return give


@pytest.fixture
def look(client):
    """The status and reason of a command now, with what became of its task."""
    def look(v):
        found = client.get(f"/api/v1/agents/{AGENT}/commands").json()["commands"]
        c = next(c for c in found if c["command"]["command_id"] == v["command_id"])
        return *result(c["command"]), c["task"]["basis"]
    return look


@pytest.fixture
def task(client):
    return lambda: client.get("/api/v1/agents").json()["agents"][0]


@pytest.fixture
def run(agent):
    """run(v) lets the agent start on a task and end its turn, with the given events between."""
    n = [2]

    def number():
        n[0] += 1
        return n[0]

    def run(v, *between, outcome="completed"):
        i = v["command_id"]
        end = IDLE | {"outcome": outcome, "error_kind": "server" if outcome == "failed" else None}
        agent(message("command.acknowledged", number(), command_id=i), message("command.handed_over", number(), {"route": "turn_end"}, command_id=i),
              message("turn.started", number(), {"trigger": "unknown"}, session_id="s1", task_id=i, evidence="inferred"),
              message("command.finished", number(), {"status": "succeeded", "reason": None, "confirmed_by": "connector"}, command_id=i),
              *[message(kind, number(), payload, session_id="s1", tool_call_id=call) for kind, call, payload in between],
              *([message("turn.ended", number(), end, session_id="s1")] if outcome else []))
    agent(registered(1), message("turn.started", 2, {"trigger": "prompt"}, session_id="s1"))
    run.number = number
    return run


def ran(call, check, end="tool.succeeded", payload=NOTHING_FOUND):
    asked = {"tool_name": "Bash", "tool_kind": "execute", "targets": [], "input_digest": "k1:1", "summary": "Run it", "effects": [], "check_kind": check,
             "rule_hits": [], "message_to_agent_id": None, "time_limit_ms": None}
    failed = {"exit_code": 1, "error_kind": "exit_code", "error_line": None, "result_digest": None, "duration_ms": None}
    return ("tool.requested", call, asked), (end, call, failed if end == "tool.failed" else payload)


def test_a_task_waits_for_the_one_before_it(run, give, ask, look, task):
    first = give("First")
    second = give("Second", after=[first["command_id"]])
    third = give("Third", after=[first["command_id"], second["command_id"]])
    assert (*result(second), second["expires_at"]) == ("pending", "waiting_dependency", None)
    assert task()["task"] == {"task_id": first["command_id"], "title": "First", "blocked_by": None, "steps_done": 0, "steps_known": 0}
    run(first)
    assert look(first) == ("succeeded", None, "agent_reported") and look(second)[:2] == ("pending", "waiting_dependency")  # the user is asked first
    a = task()
    assert (a["state"], a["reason"], a["task"]["blocked_by"]) == ("idle", "waiting_dependency", first["command_id"])
    v = ask(None, request="task.accept", task_id=first["command_id"])
    assert (v["agent_id"], v["task"]["title"], v["task"]["blocked_by"]) == (AGENT, "Second", None)  # answered with the agent
    assert look(first)[2] == "user_accepted" and look(second)[:2] == ("pending", "waiting_for_agent") and look(third)[1] == "waiting_dependency"


def test_the_24_hours_begin_when_it_is_released(run, give, ask, client):
    first = give()
    second = give(after=[first["command_id"]])
    run(first)
    ask(None, request="task.accept", task_id=first["command_id"])
    v = client.get(f"/api/v1/agents/{AGENT}/commands").json()["commands"][0]["command"]
    assert v["command_id"] == second["command_id"] and minutes(v) >= 24 * 60


def test_a_task_that_waits_is_not_sent(link, new_token, two_tenants, ask, give):
    from conftest import connected
    token = new_token(two_tenants[0])
    with link(token, connected(version="0.2.0")) as ws:
        ws.send(registered(1), turn_started(2))
        ws.confirmed(1), ws.confirmed(2)
        first = give()
        give(after=[first["command_id"]])
        last = ask("message.send", {"text": "Hello.", "remember": False})
        assert [ws.reply()[1]["command_id"] for _ in range(2)] == [first["command_id"], last["command_id"]]


@pytest.mark.parametrize("events,expected", [
    ([*ran("c1", None, payload=CHANGED), *ran("c2", "test")], "check_passed"),
    ([*ran("c1", "test"), *ran("c2", None, payload=CHANGED)], "agent_reported"),  # changed after the check
    ([*ran("c1", "test"), *ran("c2", "test", "tool.failed")], "agent_reported"),
    ([*ran("c1", "test", "tool.failed"), *ran("c2", "test")], "check_passed"),
    ([*ran("c1", "build")], "agent_reported"),
    ([], "agent_reported"),
])
def test_a_named_check_can_finish_a_task(run, give, look, events, expected):
    first = give(check="test")
    second = give(after=[first["command_id"]])
    run(first, *events)
    assert look(first)[2] == expected
    assert look(second)[1] == ("waiting_for_agent" if expected == "check_passed" else "waiting_dependency")


def test_without_a_named_check_only_the_agent_says_so(run, give, look):
    first = give()
    run(first, *ran("c1", "test"))
    assert look(first)[2] == "agent_reported"


@pytest.mark.parametrize("outcome", ["failed", "interrupted"])
def test_a_turn_that_broke_off_does_not_finish_the_task(run, give, look, ask, task, outcome):
    first = give()
    run(first, outcome=outcome)
    assert look(first)[2] is None and task()["task"]["task_id"] == first["command_id"]
    ask(None, request="task.accept", task_id=first["command_id"])  # the user may know better
    assert look(first)[2] == "user_accepted" and task()["task"] is None


def test_what_waited_for_a_cancelled_task_fails(run, give, look, ask):
    first = give()
    second = give(after=[first["command_id"]])
    third = give(after=[second["command_id"]])
    run(first, outcome="cancelled")
    assert look(first)[2] is None and look(second)[:2] == look(third)[:2] == ("failed", "dependency_cancelled")
    assert result(give(after=[first["command_id"]])) == ("failed", "dependency_cancelled")
    assert ask(None, request="task.accept", task_id=first["command_id"], http=403)["code"] == "not_allowed"


def test_a_withdrawn_task_is_cancelled(run, give, look, ask):
    first = give()
    second = give(after=[first["command_id"]])
    assert result(ask(None, request="command.withdraw", command_id=second["command_id"])) == ("failed", "withdrawn")
    third = give(after=[second["command_id"]])
    assert result(third) == ("failed", "dependency_cancelled") and look(first)[0] == "pending"


def test_a_task_can_be_opened_again(run, give, look, ask, task):
    first = give()
    run(first)
    v = ask(None, request="task.reopen", task_id=first["command_id"])
    assert v["task"]["task_id"] == first["command_id"] and look(first)[2] is None
    assert ask(None, request="task.reopen", task_id=first["command_id"], http=403)["code"] == "not_allowed"  # it is open


def test_what_cannot_be_accepted(run, give, ask, two_tenants, new_client, sign_in):
    first = give()
    assert ask(None, request="task.accept", task_id=first["command_id"], http=403)["code"] == "not_allowed"  # not even started
    assert ask(None, request="task.accept", task_id=str(uuid.uuid4()), http=400)["field"] == "task_id"
    run(first)
    other = new_client()
    sign_in(other, two_tenants[1])
    assert ask(None, request="task.accept", client=other, task_id=first["command_id"], http=400)["field"] == "task_id"


def test_circles_and_unknown_tasks_are_refused(run, give, admin, two_tenants):
    own = str(uuid.uuid4())
    r = give(after=[own], command_id=own)
    assert (r["code"], r["field"]) == ("invalid_request", "payload.depends_on")
    first = give()
    second = give(after=[first["command_id"], first["command_id"]])  # naming it twice does no harm
    for task_id, on in ((first, second), (first, first)):
        with pytest.raises(psycopg.errors.IntegrityConstraintViolation, match="circle"):
            admin.execute("insert into task_dependencies values (%s, %s, %s)", [two_tenants[0].tenant_id, task_id["command_id"], on["command_id"]])


def test_repeating_the_request_changes_nothing(run, give):
    v = give(check="test")
    assert give(check="test", command_id=v["command_id"]) == v
    assert give(check="lint", command_id=v["command_id"])["code"] == "id_conflict"


def test_a_task_of_another_agent_cannot_be_started_by_an_event(run, give, look, agent):
    """Only the agent that was given a task can start or finish it."""
    first = give()
    other = {"agent_id": "a9e10000-0000-4000-8000-000000000002"}
    agent(registered(run.number(), **other), message("turn.started", run.number(), {"trigger": "unknown"}, session_id="s2", task_id=first["command_id"], **other),
          message("turn.ended", run.number(), IDLE, session_id="s2", **other), message("turn.started", run.number(), {"trigger": "unknown"}, session_id="s1", task_id="odd"))
    assert look(first)[2] is None
