import psycopg
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from psycopg_pool import ConnectionPool, PoolTimeout


def create_app(pool: ConnectionPool, origin: str) -> FastAPI:
    app = FastAPI(title="Puppet Master", docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/health")
    def health():
        try:
            with pool.connection(timeout=2) as conn:
                conn.execute("select 1")
        except (psycopg.Error, PoolTimeout):
            return JSONResponse({"status": "degraded", "database": "unavailable"}, 503)
        return {"status": "ok", "database": "ok"}

    return app
