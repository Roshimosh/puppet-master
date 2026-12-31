"""Browser sign-in for the local release: a link that works once gives a session cookie.

Kept in memory on purpose. Sessions end when the backend restarts, as document 10 requires.
"""

import secrets
import time
from typing import NamedTuple
from uuid import UUID

CODE_SECONDS = 5 * 60
SESSION_SECONDS = 12 * 60 * 60


class Who(NamedTuple):
    tenant_id: UUID
    user_id: UUID


class SignIn:
    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._codes: dict[str, tuple[Who, float]] = {}
        self._sessions: dict[str, tuple[Who, float]] = {}

    def new_code(self, tenant_id: UUID, user_id: UUID) -> str:
        return self._add(self._codes, Who(tenant_id, user_id), CODE_SECONDS)

    def redeem(self, code: str) -> str | None:
        who, expires = self._codes.pop(code, (None, 0))  # pop is atomic, so a code cannot be used twice
        if who is None or self._clock() >= expires:
            return None
        return self._add(self._sessions, who, SESSION_SECONDS)

    def who(self, session: str) -> Who | None:
        who, expires = self._sessions.get(session, (None, 0))
        return who if self._clock() < expires else None

    def end(self, session: str) -> None:
        self._sessions.pop(session, None)

    def _add(self, store: dict, who: Who, seconds: int) -> str:
        now = self._clock()
        for key in [k for k, (_, expires) in list(store.items()) if expires <= now]:
            store.pop(key, None)
        key = secrets.token_urlsafe(32)
        store[key] = (who, now + seconds)
        return key
