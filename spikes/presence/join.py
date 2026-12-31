"""SPIKE, not product code. Adds or removes the presence hook for Claude Code sessions in this project.

    python3 spikes/presence/join.py          add the hook
    python3 spikes/presence/join.py --leave  remove it again

It writes only to .claude/settings.local.json in this repository, which is personal and kept out
of git, and it leaves every other setting as it was. Sessions started after this pick the hook up.
A session that is already open asks you to review the new hook in its /hooks menu first.
"""
import json, shlex, sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SETTINGS = REPO / ".claude" / "settings.local.json"
HOOK = Path(__file__).resolve().parent / "hook.py"
EVENTS = ["SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest",
          "Notification", "Stop", "SessionEnd"]
MARK = "spikes/presence/hook.py"


def main():
    leave = "--leave" in sys.argv
    try:
        settings = json.loads(SETTINGS.read_text())
    except (OSError, ValueError):
        settings = {}
    hooks = settings.setdefault("hooks", {})
    cmd = f"{shlex.quote(sys.executable)} {shlex.quote(str(HOOK))}" if sys.platform != "win32" else f'"{sys.executable}" "{HOOK}"'
    for event in EVENTS:
        groups = [g for g in hooks.get(event, []) if not any(MARK in h.get("command", "").replace("\\", "/") for h in g.get("hooks", []))]
        if not leave:
            entry = {"hooks": [{"type": "command", "command": cmd, "timeout": 5}]}
            if event in ("PreToolUse", "PostToolUse", "PostToolUseFailure", "PermissionRequest"):
                entry["matcher"] = "*"
            groups.append(entry)
        if groups:
            hooks[event] = groups
        else:
            hooks.pop(event, None)
    if not hooks:
        settings.pop("hooks", None)
    SETTINGS.parent.mkdir(exist_ok=True)
    SETTINGS.write_text(json.dumps(settings, indent=2) + "\n")
    print(("Removed" if leave else "Added") + f" the presence hook in {SETTINGS.relative_to(REPO)}.")


if __name__ == "__main__":
    main()
