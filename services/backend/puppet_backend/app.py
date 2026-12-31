import asyncio
import hashlib
import secrets
from datetime import datetime, timezone
from typing import Annotated, NamedTuple
from urllib.parse import urlsplit
from uuid import UUID

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Request, Response, WebSocket
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse
from psycopg_pool import ConnectionPool, PoolTimeout
from pydantic import BaseModel, ConfigDict, StringConstraints

from . import commands, intake
from .agents import agent_views
from .contract import VERSION, AgentView
from .db import tenant_tx
from .intake import Connector
from .signin import SESSION_SECONDS, SignIn

COOKIE = "puppet_session"
STATUS = {"unknown_agent": 404, "not_allowed": 403, "id_conflict": 409, "too_late": 409, "too_large": 413}  # of a rejected request. Otherwise 400.


class Member(NamedTuple):
    tenant_id: UUID
    user_id: UUID
    user: str
    tenant: str
    role: str


class NewConnector(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a tenant named in a request is an error, not ignored
    label: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


def create_app(pool: ConnectionPool, origin: str, signin: SignIn, test_mode: bool = False) -> FastAPI:
    """origin is the exact address of the interface, for example http://127.0.0.1:8765. test_mode lets synthetic connectors in."""
    app = FastAPI(title="Puppet Master", docs_url=None, redoc_url=None, openapi_url=None)
    host, bell = urlsplit(origin).netloc, intake.Bell()

    @app.middleware("http")
    async def only_our_own_pages(request: Request, call_next):
        # Host stops a web page whose name was pointed at 127.0.0.1. Origin stops other websites.
        if request.headers.get("host") != host or request.headers.get("origin", origin) != origin:
            return PlainTextResponse("Refused", 403)
        return await call_next(request)

    def member(request: Request) -> Member:
        who = signin.who(request.cookies.get(COOKIE, ""))
        if who is None:
            raise HTTPException(401)
        # Browsers always send Origin with a change, so a missing one is not a browser page of ours.
        if request.method not in ("GET", "HEAD") and "origin" not in request.headers:
            raise HTTPException(403)
        with tenant_tx(pool, who.tenant_id) as conn:  # read every time, so a removed member is out at once
            row = conn.execute(
                "select u.display_name, t.name, m.role from memberships m join users u using (user_id)"
                " join tenants t using (tenant_id) where m.user_id = %s and t.deleted_at is null",
                [who.user_id],
            ).fetchone()
        if row is None:
            raise HTTPException(401)
        return Member(who.tenant_id, who.user_id, *row)

    def owner(who: Annotated[Member, Depends(member)]) -> Member:
        if who.role != "owner":
            raise HTTPException(403)
        return who

    def find_connector(authorization: str) -> Connector | None:
        """Also finds revoked ones, so every caller has to look at the status."""
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token:
            return None
        with pool.connection() as conn:
            row = conn.execute("select * from find_connector(%s)", [_hash(token)]).fetchone()
        return row and Connector(*row)

    def connector(request: Request) -> Connector:
        found = find_connector(request.headers.get("authorization", ""))
        if found is None or found.status == "revoked":
            raise HTTPException(401)
        return found

    @app.get("/health")
    def health():
        try:
            with pool.connection(timeout=2) as conn:
                conn.execute("select 1")
        except (psycopg.Error, PoolTimeout):
            return JSONResponse({"status": "degraded", "database": "unavailable"}, 503)
        return {"status": "ok", "database": "ok"}

    @app.get("/signin")
    def sign_in(code: str = ""):
        session = signin.redeem(code)
        if session is None:
            return PlainTextResponse("This link has expired or was already used.", 403)
        response = RedirectResponse("/", 303)
        response.set_cookie(COOKIE, session, max_age=SESSION_SECONDS, httponly=True, samesite="strict")
        return response

    @app.post("/api/v1/sign-out", status_code=204)
    def sign_out(request: Request, response: Response, _: Annotated[Member, Depends(member)]):
        signin.end(request.cookies[COOKIE])
        response.delete_cookie(COOKIE)

    @app.get("/api/v1/me")
    def me(who: Annotated[Member, Depends(member)]):
        return {"user": who.user, "tenant": who.tenant, "role": who.role}

    @app.get("/api/v1/connectors")
    def list_connectors(who: Annotated[Member, Depends(member)]):
        with tenant_tx(pool, who.tenant_id) as conn:
            rows = conn.execute(
                "select connector_id, label, status, synthetic, last_seen_at, created_at from connectors order by created_at"
            ).fetchall()
        names = ("connector_id", "label", "status", "synthetic", "last_seen_at", "created_at")
        return {"connectors": [dict(zip(names, row)) for row in rows]}

    @app.post("/api/v1/connectors", status_code=201)
    def register_connector(body: NewConnector, who: Annotated[Member, Depends(owner)]):
        token = secrets.token_urlsafe(32)
        with tenant_tx(pool, who.tenant_id) as conn:
            row = conn.execute(
                "insert into connectors (tenant_id, label, token_hash) values (%s, %s, %s) returning connector_id",
                [who.tenant_id, body.label, _hash(token)],
            ).fetchone()
        return {"connector_id": row[0], "token": token}  # the only time the token is shown

    @app.post("/api/v1/connectors/{connector_id}/revoke", status_code=204)
    def revoke_connector(connector_id: UUID, who: Annotated[Member, Depends(owner)]):
        with tenant_tx(pool, who.tenant_id) as conn:
            found = conn.execute(
                "update connectors set status = 'revoked', revoked_at = coalesce(revoked_at, now()) where connector_id = %s",
                [connector_id],
            ).rowcount
        if not found:
            raise HTTPException(404)

    @app.get("/api/v1/agents")
    def list_agents(who: Annotated[Member, Depends(member)]) -> dict[str, list[AgentView]]:
        with tenant_tx(pool, who.tenant_id) as conn:
            now = datetime.now(timezone.utc)
            commands.expire(conn, now)
            return {"agents": agent_views(conn, now)}

    async def body(request: Request) -> bytes:
        return await request.body()

    @app.post("/api/v1/commands")
    def ask(who: Annotated[Member, Depends(member)], request: Annotated[bytes, Depends(body)]):
        """Takes the messages of requests.schema.json. Phase B3 moves them to the web client's own connection."""
        with tenant_tx(pool, who.tenant_id) as conn:
            kind, payload = commands.handle(conn, commands.Asker(who.tenant_id, who.user_id, who.role), request, datetime.now(timezone.utc))
        bell.ring()
        status = STATUS.get(payload.code, 400) if kind == "request.rejected" else 200
        return JSONResponse({"schema_version": VERSION, "type": kind, "payload": payload.model_dump(mode="json")}, status)

    @app.get("/api/v1/agents/{agent_id}/commands")
    def list_commands(agent_id: UUID, who: Annotated[Member, Depends(member)]):
        with tenant_tx(pool, who.tenant_id) as conn:
            found = commands.history(conn, agent_id, datetime.now(timezone.utc))
        if found is None:
            raise HTTPException(404)
        return {"commands": found}

    @app.get("/api/v1/connector/self")
    def connector_self(who: Annotated[Connector, Depends(connector)]):
        return {"connector_id": who.connector_id, "status": who.status}

    @app.websocket("/api/v1/connector/link")
    async def connector_link(ws: WebSocket):
        # The check above is for ordinary requests only. A connector is not a web page, so it has no Origin.
        if ws.headers.get("host") != host or "origin" in ws.headers:
            await ws.close(1008)
            return
        await intake.serve(ws, pool, await asyncio.to_thread(find_connector, ws.headers.get("authorization", "")), test_mode, bell)

    return app


def _hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()  # enough for a random 256-bit token
