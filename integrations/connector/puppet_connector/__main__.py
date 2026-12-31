"""uv run python -m puppet_connector setup | share FOLDER --name NAME | settings | token | run"""

import argparse
import getpass
import json
import logging
import os
import secrets
import signal
import sys
import threading
from pathlib import Path

from .connector import Connector
from .desk import HOLD_SECONDS
from .hooks import settings
from .link import check_address
from .protect import protect, unprotect
from .store import Store

DATA = Path(os.environ.get("PUPPET_CONNECTOR_DATA", Path(__file__).parents[1] / ".data"))
PORT = int(os.environ.get("PUPPET_HOOK_PORT", 8766))
LIMIT = float(os.environ.get("PUPPET_HOLD_SECONDS", HOLD_SECONDS))  # a shorter limit of a pause, for tests. It cannot be longer.


def main() -> None:
    parser = argparse.ArgumentParser(prog="puppet_connector", description="Shows Claude Code sessions in Puppet Master and passes on what the user asks of them.")
    commands = parser.add_subparsers(dest="command", required=True)
    setup = commands.add_parser("setup", help="keep the connector's token, which is asked for or read from the input")
    setup.add_argument("--backend", default="ws://127.0.0.1:8765")
    share = commands.add_parser("share", help="agree to share the sessions in one folder")
    share.add_argument("folder", type=Path)
    share.add_argument("--name", required=True, help="how the agent is called in Puppet Master")
    commands.add_parser("settings", help="print the hooks for Claude Code's settings")
    commands.add_parser("token", help="print the value for PUPPET_HOOK_TOKEN")
    commands.add_parser("run", help="start the connector")
    given = parser.parse_args()

    if given.command == "settings":
        return print(json.dumps(settings(PORT), indent=2))
    DATA.mkdir(mode=0o700, parents=True, exist_ok=True)
    kept = DATA / "credentials"
    if given.command == "setup":
        check_address(given.backend)
        token = (getpass.getpass("Connector token: ") if sys.stdin.isatty() else sys.stdin.readline()).strip()
        old = json.loads(unprotect(kept.read_bytes())) if kept.exists() else {"hook_token": secrets.token_urlsafe(32), "key": secrets.token_hex(32)}
        kept.touch(mode=0o600)
        kept.write_bytes(protect(json.dumps(old | {"backend": given.backend, "token": token}).encode()))
        return
    if given.command == "share":
        store = Store(DATA / "queue.db")
        store.share(str(given.folder.resolve(strict=True)), given.name)
        return store.close()
    if not kept.exists():
        sys.exit("Run setup first.")
    c = json.loads(unprotect(kept.read_bytes()))
    if given.command == "token":
        return print(c["hook_token"])

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    logging.getLogger("websockets").setLevel(logging.WARNING)  # its messages can contain what is sent
    store = Store(DATA / "queue.db")
    connector = Connector(store, bytes.fromhex(c["key"]), c["hook_token"], c["backend"], c["token"], PORT, hold_seconds=LIMIT)
    leave = threading.Event()
    for name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        if number := getattr(signal, name, None):
            signal.signal(number, lambda *_: leave.set())
    connector.start()
    print(f"Listening for hooks on 127.0.0.1:{connector.server.port}", flush=True)
    while not leave.wait(1):  # a wait without an end cannot be interrupted on Windows
        pass
    connector.stop()
    store.close()


if __name__ == "__main__":
    main()
