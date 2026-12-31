from contextlib import contextmanager
from uuid import UUID

from psycopg_pool import ConnectionPool


@contextmanager
def tenant_tx(pool: ConnectionPool, tenant_id: UUID):
    """One transaction limited to one tenant. The tenant must come from a credential, never from a request."""
    with pool.connection() as conn, conn.transaction():
        conn.execute("select set_config('app.tenant_id', %s, true)", [str(tenant_id)])
        yield conn
