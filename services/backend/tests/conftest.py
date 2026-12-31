import socket

import pytest

from puppet_backend.cluster import Cluster


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def cluster(tmp_path_factory):
    """A real PostgreSQL in a throwaway folder, away from any other database."""
    c = Cluster(tmp_path_factory.mktemp("pg") / "data", free_port())
    c.start()
    yield c
    c.stop()
