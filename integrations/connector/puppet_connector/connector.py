"""Puts the parts together: hooks in, queue on disk, link out, and a look at the session list when it is quiet."""

import json
import logging
import shutil
import subprocess
import threading
import time
from typing import Callable

from .claude_code import CHECK_EVERY, ClaudeCode
from .desk import HOLD_SECONDS, Desk
from .hooks import Server
from .link import Link
from .store import Store

log = logging.getLogger(__name__)


def list_sessions() -> list | None:
    """The output of claude agents --json, or None when that failed."""
    program = shutil.which("claude")
    if program is None:
        return None
    try:
        done = subprocess.run([program, "agents", "--json"], stdin=subprocess.DEVNULL, capture_output=True, timeout=30,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        listed = json.loads(done.stdout) if done.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None
    return listed if isinstance(listed, list) else None


class Connector:
    def __init__(self, store: Store, key: bytes, hook_token: str, url: str, token: str, port: int, list_sessions: Callable[[], list | None] = list_sessions,
                 hold_seconds: float = HOLD_SECONDS):
        self.store, self._list_sessions = store, list_sessions
        self.claude = ClaudeCode(store, key)
        self.claude.restarted(time.time())
        self.server = Server(port, hook_token, self._hook, answer=lambda *hook: self.desk.answer(*hook),
                             written=lambda *hook: self.desk.written(*hook))
        self.desk = Desk(store, self.claude, self.server.submit, hold_seconds)
        self.desk.restarted(time.time())
        self.claude.on_over = self.desk.checked
        self.link = Link(url, token, store, self._connected, lambda: self.server.submit(self._revoked), self.command)
        self._stopping, self._sharing, self._next_check = threading.Event(), True, 0.0
        self._clock = threading.Thread(target=self._tick, daemon=True)

    def start(self) -> None:
        for part in (self.server, self.link, self._clock):
            part.start()

    def stop(self) -> None:
        if not self._stopping.is_set():
            self._stopping.set()
            self.desk.close()
            self.server.stop()
            self.link.stop()
            if self._clock.is_alive():
                self._clock.join(5)

    # On the worker's thread

    def _hook(self, body, at: float, *note) -> None:
        if not self._sharing:
            return
        if self.server.dropped:
            lost, self.server.dropped = self.server.dropped, 0
            self.store.add("events.lost", {"reason": "buffer_full", "first_lost_sequence": None, "lost_count": lost}, at)
        self.claude.handle(body, at, *note)

    def _revoked(self) -> None:
        self._sharing = False
        self.claude.open.clear()
        self.desk.forget()
        self.store.forget()

    def _reconnected(self, forgotten: bool) -> None:
        if forgotten:
            self.claude.register_all(time.time())
        self.claude.check_soon(time.time())
        self._next_check = 0

    def _look(self) -> None:
        now = time.time()
        began = self.claude.begin_check(now)
        if began[0] and now >= self._next_check:
            self._next_check = now + CHECK_EVERY / 2  # also the pause after a list that failed
            threading.Thread(target=self._list, args=(began,), daemon=True).start()

    # On other threads

    def command(self, kind: str, payload: dict) -> None:
        self.server.submit(lambda: self._sharing and self.desk.receive(kind, payload, time.time()))

    def _connected(self, forgotten: bool) -> None:
        self.server.submit(lambda: self._reconnected(forgotten))

    def _list(self, began) -> None:
        listed = self._list_sessions()
        if listed is None:
            log.warning("The list of sessions could not be read")
        else:
            self.server.submit(lambda: self.claude.checked(listed, began, time.time()))

    def _tick(self) -> None:
        while not self._stopping.wait(5):
            if self._sharing:
                self.store.trim(time.time())
                self.server.submit(self._look)
                self.server.submit(lambda: self.desk.tick(time.time()))
