import os
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path

from conftest import free_port
from puppet_backend.cluster import Cluster
from puppet_backend.__main__ import local_owner


def test_the_first_start_creates_one_owner_and_later_starts_reuse_it(cluster, admin):
    admin.execute("truncate tenants, users cascade")
    first = local_owner(cluster.admin_dsn)
    assert local_owner(cluster.admin_dsn) == first
    rows = admin.execute("select tenant_id, user_id, role from memberships").fetchall()
    assert rows == [(first.tenant_id, first.user_id, "owner")]


def test_stopping_the_program_stops_its_database(tmp_path):
    port, db_port = free_port(), free_port()
    env = os.environ | {"PUPPET_DATA": str(tmp_path), "PUPPET_PORT": str(port), "PUPPET_DB_PORT": str(db_port)}
    windows = sys.platform == "win32"
    program = subprocess.Popen(
        [sys.executable, "-m", "puppet_backend"], env=env, cwd=Path(__file__).parents[1], text=True,
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if windows else 0)
    database = Cluster(tmp_path / "postgres", db_port)
    try:
        assert "/signin?code=" in program.stdout.readline()
        wait_until_open(port)
        assert database.running()
        program.send_signal(signal.CTRL_BREAK_EVENT if windows else signal.SIGTERM)
        program.wait(30)
        assert not database.running()
        assert program.returncode == 0
    finally:
        program.kill()
        program.stdout.close()
        database.stop()


def wait_until_open(port):
    for _ in range(100):
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.1)
    raise AssertionError("the program did not open its port")
