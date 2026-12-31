"""The connection to the backend: sends the queue, waits for confirmations and connects again when it breaks."""

import asyncio
import json
import logging
import threading
import time
import uuid
from typing import Callable
from urllib.parse import urlsplit

from websockets.asyncio.client import ClientConnection, connect
from websockets.exceptions import WebSocketException

from .store import Store, time_text

VERSION = "0.2.0"  # from here on commands are carried out
HEARTBEAT_SECONDS = 5
LONGEST_WAIT = 30

log = logging.getLogger(__name__)


def check_address(url: str) -> None:
    parts = urlsplit(url)
    if parts.scheme != "wss" and not (parts.scheme == "ws" and parts.hostname in ("127.0.0.1", "::1", "localhost")):
        raise ValueError("The backend needs a wss:// address, or ws:// on this computer")


class Refused(Exception):
    pass


class Link(threading.Thread):
    def __init__(self, url: str, token: str, store: Store, on_connected: Callable[[bool], None], on_revoked: Callable[[], None],
                 on_command: Callable[[str, dict], None]):
        """on_connected is told whether the backend has forgotten what it had confirmed before."""
        super().__init__(daemon=True)
        check_address(url)
        self.refused = None  # the last code of connection.refused
        self._url, self._token, self._store = url.rstrip("/") + "/api/v1/connector/link", token, store
        self._on_connected, self._on_revoked, self._on_command = on_connected, on_revoked, on_command
        self._loop, self._news, self._leaving = asyncio.new_event_loop(), asyncio.Event(), False
        store.on_add = self._wake

    def _wake(self) -> None:
        try:
            self._loop.call_soon_threadsafe(self._news.set)
        except RuntimeError:
            pass  # the loop is closed, because we are leaving

    def stop(self) -> None:
        """Says goodbye, so that the user sees a departure and not a fault."""
        self._leaving = True
        if not self.is_alive():
            return self._loop.close()
        self._wake()
        self.join(5)

    def run(self) -> None:
        with asyncio.Runner(loop_factory=lambda: self._loop) as runner:
            runner.run(self._stay_connected())

    async def _stay_connected(self) -> None:
        wait = 0.5
        while not self._leaving:
            accepted = time.monotonic()
            try:
                async with connect(self._url, additional_headers={"Authorization": f"Bearer {self._token}"}, proxy=None, open_timeout=5, close_timeout=2) as ws:
                    await self._talk(ws)
            except Refused as e:
                self.refused = str(e)
                log.error("The backend refused the connection: %s", self.refused)
                if self.refused == "revoked":
                    return self._on_revoked()
                wait = LONGEST_WAIT
            except (OSError, WebSocketException, TimeoutError) as e:
                log.info("No connection to the backend: %s", type(e).__name__)
            if time.monotonic() - accepted > 10:
                wait = 0.5
            until = time.monotonic() + wait
            while not self._leaving and time.monotonic() < until:
                await asyncio.sleep(0.1)
            wait = min(wait * 2, LONGEST_WAIT)

    def _message(self, kind: str, payload: dict) -> str:
        return json.dumps({"schema_version": "1.0", "event_id": str(uuid.uuid4()), "type": kind, "stream_id": self._store.stream_id,
                           "occurred_at": time_text(time.time()), "time_source": "connector", "evidence": "observed",
                           "source": {"mechanism": "connector", "name": "link"}, "synthetic": False, "payload": payload})

    async def _talk(self, ws: ClientConnection) -> None:
        store = self._store
        await ws.send(self._message("connector.connected", {"connector_version": VERSION, "first_sequence": store.first, "last_sequence": store.last}))
        answer = json.loads(await asyncio.wait_for(ws.recv(), 10))
        if answer["type"] != "connection.accepted":
            raise Refused(answer["payload"].get("code", "not_allowed"))
        self.refused, confirmed = None, answer["payload"]["confirmed_sequence"]
        forgotten = confirmed < store.confirmed
        store.confirm(confirmed)
        self._on_connected(forgotten)
        listening, sending = asyncio.ensure_future(self._listen(ws)), asyncio.ensure_future(self._send(ws, confirmed))
        try:
            await asyncio.wait({listening, sending}, return_when=asyncio.FIRST_COMPLETED)
            if sending.done() and not sending.exception():
                await asyncio.wait({listening}, timeout=2)  # the backend closes after our goodbye
            for task in (listening, sending):
                if task.done():
                    task.result()
        finally:
            listening.cancel()
            sending.cancel()
            await asyncio.gather(listening, sending, return_exceptions=True)

    async def _send(self, ws: ClientConnection, sent: int) -> None:
        beat = 0.0
        while True:
            self._news.clear()
            rows = self._store.after(sent, 100)
            for sequence, body in rows:
                await ws.send(body)
                sent = sequence
            if time.monotonic() >= beat:
                await ws.send(self._message("heartbeat", {"last_sequence": sent}))
                beat = time.monotonic() + HEARTBEAT_SECONDS
            if rows:
                continue
            if self._leaving:
                return await ws.send(self._message("connector.disconnected", {"reason": "shutdown"}))
            try:
                await asyncio.wait_for(self._news.wait(), max(0, beat - time.monotonic()))
            except TimeoutError:
                pass

    async def _listen(self, ws: ClientConnection) -> None:
        async for text in ws:
            message = json.loads(text)
            kind, payload = message["type"], message["payload"]
            if kind == "events.confirmed":
                self._store.confirm(payload["sequence"])
            elif kind in ("command.send", "command.withdraw"):
                self._on_command(kind, payload)
            elif kind == "events.resend":
                for sequence, body in self._store.after(payload["from_sequence"] - 1):
                    if sequence <= payload["to_sequence"]:
                        await ws.send(body)
            elif kind == "event.rejected":  # a fault in this program, or a backend that does not know the agent
                log.warning("The backend rejected event %s: %s %s", payload["sequence"], payload["code"], payload["field"])
            elif kind == "connection.refused":
                raise Refused(payload["code"])
