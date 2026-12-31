"""Append an office answer using the routing information in the original mailbox."""
import json, os, sys, tempfile, time
from pathlib import Path


def main():
    _, flag, mid, text = sys.argv
    if flag != "--id" or not text.strip():
        return "Usage: reply.py --id ID 'answer'"
    root = Path(os.environ.get("PM_RELAY") or Path.home() / ".puppet-master" / "relay")
    for path in (root / "mailbox").glob("*.jsonl"):
        for line in path.read_text().splitlines():
            m = json.loads(line)
            if m["id"] != mid:
                continue
            reply = {"at": int(time.time()*1000), "id": mid, "from": m["to"], "text": text}
            if m.get("from_side"):
                reply["to_side"] = m["from_side"]
            with (root / "replies.jsonl").open("a") as f:
                f.write(json.dumps(reply) + "\n")
            return f"Reply saved for {mid}."
    return "Message not found."


if __name__ == "__main__":
    try:
        print(main())
    except Exception:
        print("Could not save reply.")
