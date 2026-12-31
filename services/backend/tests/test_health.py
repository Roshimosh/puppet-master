from fastapi.testclient import TestClient
from psycopg_pool import ConnectionPool

from puppet_backend.app import create_app
from puppet_backend.migrate import migrate
from puppet_backend.signin import SignIn

from conftest import ORIGIN


def test_health_is_ok_when_the_database_answers(cluster):
    migrate(cluster.admin_dsn, cluster.app_password)
    with ConnectionPool(cluster.app_dsn, min_size=1, max_size=2, open=True) as pool:
        r = TestClient(create_app(pool, ORIGIN, SignIn()), base_url=ORIGIN).get("/health")
    assert (r.status_code, r.json()) == (200, {"status": "ok", "database": "ok"})


def test_health_says_so_when_the_database_is_down(cluster):
    dead = cluster.app_dsn.replace(f"port={cluster.port}", "port=1")
    pool = ConnectionPool(dead, min_size=0, max_size=1, open=True, timeout=0.5, reconnect_timeout=0)
    try:
        r = TestClient(create_app(pool, ORIGIN, SignIn()), base_url=ORIGIN).get("/health")
    finally:
        pool.close()
    assert (r.status_code, r.json()) == (503, {"status": "degraded", "database": "unavailable"})
