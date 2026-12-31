"""The address on this computer that Claude Code's hooks call.

A hook is answered before anything is done with it, always with "no opinion". A fault in here can therefore not stop or slow the agent.
"""

import hmac
import json
import logging
import queue
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable

MAX_BODY = 10 * 1024 * 1024
HTTP_EVENTS = ("UserPromptSubmit", "PreToolUse", "PermissionRequest", "PostToolUse", "PostToolUseFailure", "PermissionDenied", "PostToolBatch",
               "SubagentStart", "SubagentStop", "Stop", "StopFailure", "Interrupt", "Elicitation", "ElicitationResult", "SessionEnd")

log = logging.getLogger(__name__)


def settings(port: int) -> dict:
    """The hook entries for Claude Code. They name the variable that holds the token, never the token."""
    call = {"type": "http", "url": f"http://127.0.0.1:{port}/hook", "timeout": 2,
            "headers": {"Authorization": "Bearer $PUPPET_HOOK_TOKEN"}, "allowedEnvVars": ["PUPPET_HOOK_TOKEN"]}
    python = getattr(sys, "_base_executable", None) or sys.executable  # without the launcher of the virtual environment
    start = {"type": "command", "command": python, "args": ["-I", "-S", str(Path(__file__).with_name("forward.py")), str(port)], "timeout": 5}
    return {"hooks": {"SessionStart": [{"hooks": [start]}],
                      **{event: [{"hooks": [call | ({"timeout": 1} if event == "SessionEnd" else {})]}] for event in HTTP_EVENTS}}}


class _Http(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False  # on Windows it would let another program take the same address


class Server:
    """Answers on many threads and works on one, in the order of arrival."""

    def __init__(self, port: int, token: str, handle: Callable[[object, float], None], max_jobs: int = 1000):
        self.jobs: queue.Queue = queue.Queue(max_jobs)
        self.dropped = 0  # hooks that came faster than they could be handled
        self._handle = handle
        expected = f"Bearer {token}".encode()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            timeout = 2

            def do_POST(self):
                given = self.headers.get("Authorization", "").encode("utf-8", "replace")
                if self.path != "/hook" or self.headers.get("Host") != f"127.0.0.1:{outer.port}" or not hmac.compare_digest(given, expected):
                    return self._answer(401, b"")
                size = self.headers.get("Content-Length", "")
                body = self.rfile.read(int(size)) if size.isdecimal() and int(size) <= MAX_BODY else None
                at = time.time()
                self._answer(200, b"{}")
                if body is None:
                    log.warning("A hook was too large to read")
                else:
                    outer.submit(lambda: outer._handle(json.loads(body), at))

            def _answer(self, status, body):
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                self.wfile.flush()

            def log_message(self, *_):
                pass

        class Quiet(_Http):
            def handle_error(self, request, client_address):  # the usual one prints a trace
                log.warning("A hook could not be read: %s", type(sys.exc_info()[1]).__name__)

        self._http = Quiet(("127.0.0.1", port), Handler)
        self.port = self._http.server_address[1]
        self._threads = [threading.Thread(target=self._http.serve_forever, args=(0.1,), daemon=True), threading.Thread(target=self._work, daemon=True)]

    def submit(self, job: Callable[[], None]) -> None:
        """Runs job on the worker's thread, or drops it when too much is waiting."""
        try:
            self.jobs.put_nowait(job)
        except queue.Full:
            self.dropped += 1

    def _work(self) -> None:
        while True:
            job = self.jobs.get()
            try:
                if job is None:
                    return
                job()
            except Exception as e:  # neither the text of the error nor a trace may be logged, because both can hold content
                log.warning("A hook could not be handled: %s", type(e).__name__)
            finally:
                self.jobs.task_done()

    def start(self) -> None:
        for t in self._threads:
            t.start()

    def stop(self) -> None:
        self._http.shutdown()
        self._http.server_close()
        self.jobs.put(None)
        self._threads[1].join(5)
