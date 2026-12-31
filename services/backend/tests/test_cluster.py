import psycopg
import pytest

from puppet_backend.cluster import Cluster
from puppet_backend.migrate import migrate


def test_database_listens_only_on_this_computer(cluster):
    with psycopg.connect(cluster.admin_dsn) as conn:
        assert conn.execute("show listen_addresses").fetchone()[0] == "127.0.0.1"


def test_database_refuses_a_wrong_password(cluster):
    with pytest.raises(psycopg.OperationalError):
        psycopg.connect(cluster.admin_dsn, password="wrong").close()


def test_starting_twice_keeps_the_data_and_the_passwords(cluster):
    with psycopg.connect(cluster.admin_dsn) as conn:
        conn.execute("create table if not exists kept (x int)")
    again = Cluster(cluster.data_dir, cluster.port)
    again.start()
    with psycopg.connect(again.admin_dsn) as conn:
        assert conn.execute("select to_regclass('kept')").fetchone()[0] == "kept"
        conn.execute("drop table kept")


def test_each_migration_runs_once(cluster):
    migrate(cluster.admin_dsn, cluster.app_password)
    assert migrate(cluster.admin_dsn, cluster.app_password) == []


def test_the_backend_role_is_ordinary(cluster):
    migrate(cluster.admin_dsn, cluster.app_password)
    with psycopg.connect(cluster.app_dsn) as conn:
        row = conn.execute(
            "select rolsuper, rolbypassrls, rolcreatedb, rolcreaterole from pg_roles where rolname = current_user"
        ).fetchone()
        assert row == (False, False, False, False)
        owned = conn.execute("select count(*) from pg_tables where tableowner = current_user").fetchone()[0]
        assert owned == 0
