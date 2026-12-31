"""What is kept of a tool call at the basic level of consent (document 10), and what never is."""

import time
import json
import os

import pytest

from puppet_connector.describe import Project, redact

ROOT = os.path.abspath(os.sep + os.path.join("work", "Shop"))
P = Project(ROOT, b"k" * 32)


def tool(name, **fields):
    return P.describe(name, fields, ROOT)


@pytest.mark.parametrize("command,summary,effects,check", [
    ("git push origin main", "git push", ["publishes"], None),
    ("cd web && npm test -- --secret=x", "npm test", [], "test"),
    ("uv run pytest -q", "uv run", [], "test"),
    ("npx eslint .", "npx eslint", [], "lint"),
    ("python -m mypy src", "python", [], "typecheck"),
    ("npm run build", "npm run", [], "build"),
    ("rm -rf build && git reset --hard", "rm, git reset", ["deletes", "overwrites"], None),
    ("Remove-Item -Recurse x", "remove-item", ["deletes"], None),
    ("C:\\tools\\git.exe status", "git status", [], None),
    ("FOO=secret ./deploy-hunter2 --password hunter2", "Run a command", [], None),
    ("git hunter2", "git", [], None),
    ("", "Run a command", [], None),
])
def test_a_command_is_reduced_to_known_words(command, summary, effects, check):
    d = tool("Bash", command=command, description="hunter2")
    assert (d["summary"], d["effects"], d["check_kind"], d["tool_kind"]) == (summary, effects, check, "execute")
    assert "hunter2" not in json.dumps(d) and "secret" not in json.dumps(d)


def test_paths_are_relative_and_outside_ones_have_no_name():
    inside = tool("Read", file_path=os.path.join(ROOT, "src", "app.py"))
    assert (inside["targets"], inside["summary"], inside["tool_kind"]) == ([{"path": "src/app.py", "outside": False}], "Read src/app.py", "read")
    for path in (os.path.join(ROOT, "..", "private", "x.txt"), ROOT + "-other/x.txt", "\\\\server\\share\\x.txt", "Z:\\x.txt"):
        d = tool("Edit", file_path=path, old_string="a", new_string="b")
        if os.name != "nt" and "\\" in path:
            continue
        assert (d["targets"], d["summary"]) == ([{"path": None, "outside": True}], "Edit a file outside the project"), path


def test_a_relative_path_starts_in_the_present_folder():
    d = P.describe("Write", {"file_path": "a.txt", "content": "hunter2"}, os.path.join(ROOT, "sub"))
    assert d["targets"] == [{"path": "sub/a.txt", "outside": False}] and "hunter2" not in json.dumps(d)


def test_only_the_host_of_an_address_is_kept():
    d = tool("WebFetch", url="https://user:pw@example.com:8443/a?token=hunter2", prompt="hunter2")
    assert (d["targets"], d["summary"]) == ([{"host": "example.com", "outside": True}], "Fetch from example.com")
    assert tool("WebFetch", url="http://[bad")["targets"] == []


@pytest.mark.parametrize("name,kept,kind", [
    ("Agent", "Agent", "delegate"), ("AskUserQuestion", "AskUserQuestion", "ask_user"), ("SendMessage", "SendMessage", "message"),
    ("mcp__docs__search", "mcp__docs__search", "other"), ("mcp__a b__" + "x" * 80, "mcp", "other"), ("<script>", "other", "other"), (None, "other", "other")])
def test_tool_names(name, kept, kind):
    d = P.describe(name, {}, ROOT)
    assert (d["tool_name"], d["tool_kind"]) == (kept, kind)


def test_other_text_is_never_kept():
    for name in ("Agent", "Grep", "WebSearch", "AskUserQuestion", "ExitPlanMode", "SendMessage", "TodoWrite", "mcp__x__y", "Whatever"):
        d = tool(name, prompt="hunter2", pattern="hunter2", query="hunter2", description="hunter2", questions=[{"question": "hunter2"}],
                 plan="hunter2", to="hunter2", message="hunter2", new_field="hunter2")
        assert "hunter2" not in json.dumps(d), name


def test_fingerprints_show_equality_and_need_the_key():
    a, b = tool("Bash", command="git push")["input_digest"], tool("Bash", command="git push", timeout=5)["input_digest"]
    assert a == tool("Bash", command="git push")["input_digest"] != b and a.startswith("k1:")
    assert a != Project(ROOT, b"j" * 32).describe("Bash", {"command": "git push"}, ROOT)["input_digest"]
    assert P.result_digest("2 passed in 0.31s") == P.result_digest("2 passed in 4.02s") != P.result_digest("3 passed in 0.31s")
    assert P.ref == Project(ROOT, b"k" * 32).ref and ROOT not in P.ref


def test_the_time_limit_only_when_stated():
    assert tool("Bash", command="ls", timeout=5000)["time_limit_ms"] == 5000
    assert tool("Bash", command="ls", timeout="soon")["time_limit_ms"] is None is tool("Bash", command="ls")["time_limit_ms"]


# Made when the test runs, so that no realistic token is in this public repository.
SECRETS = {
    "private-key": "-----BEGIN RSA " + "PRIVATE KEY-----\nMIIabc",
    "address-credentials": "postgres://" + "bob:hunter2" + "@db/x",
    "known-token": "gh" + "p_" + "a1B2" * 9,
    "signed-web-token": "ey" + "J" + "hbGci.eyJzdWIi.c2ln",
    "authorisation": "Authorization" + ": Basic " + "aHVudGVyMg==",
    "named-secret": "PASSWORD" + "=hunter2",
    "command-line-sign-in": "curl -u " + "bob:hunter2",
    "email": "bob" + "@example.com",
    "randomness": "x" + "aB3dE6gH9jK2mN5pQ8sT1vW4",
}


@pytest.mark.parametrize("rule", SECRETS)
def test_redaction(rule):
    once = redact("before " + SECRETS[rule] + " after")
    assert f"[redacted:{rule}]" in once and "hunter2" not in once
    assert redact(once) == once  # the backend may run the rules again


def test_harmless_text_is_left_alone():
    for text in ("src/components/TokenList.tsx", "docs/password-reset.md", "tests/test_authorization.py", "git push"):
        assert redact(text) == text


def test_a_secret_in_a_file_name_is_removed():
    assert SECRETS["known-token"] not in json.dumps(tool("Read", file_path=os.path.join(ROOT, SECRETS["known-token"] + ".txt")))


def test_hostile_text_is_quick_and_carries_no_control_characters():
    assert len(redact("a@" * 500_000)) <= 2100
    assert redact("a\x1b[31m\u202eb\0") == "a[31mb"
    assert tool("Bash", command="git " * 300_000)["summary"] == "git"


HEREDOC = """git commit -m "$(cat <<'EOF'
Say "tidy" and don't
rm the old helper; git push
EOF
)" && git status"""


@pytest.mark.parametrize("name,command,summary,effects", [
    ("Bash", 'git commit -m "tidy\nrm the old helper"', "git commit", []),
    ("Bash", "git commit -m 'one; rm two' && git push", "git commit, git push", ["publishes"]),
    ("Bash", 'echo "say \\"hi\\"; rm x"; ls', "echo, ls", []),
    ("Bash", "echo 'it'\\''s; rm x'; ls", "echo, ls", []),
    ("Bash", HEREDOC, "git commit, git status", []),
    ("Bash", "cat > a.sh <<EOF\nrm -rf x\nEOF\nrm a.sh", "cat, rm", ["deletes"]),
    ("Bash", "cat <<-'END' | grep x\n\trm y\n\tEND\nls", "cat, grep, ls", []),
    ("Bash", "ls # don't\nrm x", "ls, rm", ["deletes"]),
    ("Bash", "git log 'push' \"rm\"", "git log", []),
    ("Bash", '"/usr/bin/git" push', "git push", ["publishes"]),
    ("Bash", "npm test \\\n  && git push", "npm test, git push", ["publishes"]),
    # What cannot be read says too little.
    ("Bash", "ls; echo it's done\nrm x", "ls, echo", []),
    ("Bash", "ls\ncat <<EOF\nrm x", "ls, cat", []),
    ("PowerShell", "git commit -m @'\ntidy \"it\nrm x\n'@; git push", "git commit, git push", ["publishes"]),
    ("PowerShell", 'ls "C:\\work\\"; rm x', "ls, rm", ["deletes"]),
    ("PowerShell", 'echo "a `"; rm x"', "echo", []),
])
def test_quoted_text_is_not_a_command(name, command, summary, effects):
    d = tool(name, command=command)
    assert (d["summary"], d["effects"]) == (summary, effects)


def test_a_command_full_of_openings_is_read_quickly():
    started = time.monotonic()
    for piece in ("<<A\n", '"', "'x' ", "\\", "@'\n", "# "):
        for name in ("Bash", "PowerShell"):
            tool(name, command=piece * 10_000)
    assert time.monotonic() - started < 2
