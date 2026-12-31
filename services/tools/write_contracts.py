"""Writes contracts/ from the backend's code and from the examples in documents 05 and 06.
Run it from services/backend: uv run python ../tools/write_contracts.py"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "services/backend"))
from puppet_backend.contract import EVENTS, REPLIES, REQUESTS, UPDATES  # noqa: E402


def _dump(value) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def files() -> dict[str, str]:
    def blocks(name):
        text = next((ROOT / "docs/assessment").glob(name)).read_text(encoding="utf-8")
        return [json.loads(b) for b in re.findall(r"```json\n(.*?)```", text, re.S)]

    events, updates, states, replies = blocks("05-*.md")
    out = {f"{name}.schema.json": _dump({"$schema": "https://json-schema.org/draft/2020-12/schema", **adapter.json_schema()})
           for name, adapter in {"events": EVENTS, "link-replies": REPLIES, "requests": REQUESTS, "updates": UPDATES}.items()}
    out |= {f"examples/{name}.json": _dump(value) for name, value in
            {"events": events, "updates": updates, "state-scenarios": states, "link-replies": replies}.items()}
    messages, *rest = blocks("06-*.md")
    out["examples/command-messages.json"] = _dump(messages)
    out["examples/command-scenarios.json"] = _dump(rest[-1])
    return out


if __name__ == "__main__":
    for name, text in files().items():
        path = ROOT / "contracts" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        print(path.relative_to(ROOT))
