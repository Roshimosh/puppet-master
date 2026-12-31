"""Puppet Master's own PostgreSQL: its own data folder, port and passwords."""

import json
import os
import secrets
import shutil
import subprocess
import tempfile
from pathlib import Path

ADMIN = "puppet_admin"  # owns the tables, used only for set-up and upgrades
APP = "puppet_app"  # what the running backend uses

# Small on purpose: the first release runs beside the user's own programs.
CONFIG = """
listen_addresses = '127.0.0.1'
port = {port}
max_connections = 20
shared_buffers = 32MB
"""


def find_bin() -> Path:
    if folder := os.environ.get("PUPPET_PG_BIN"):
        return Path(folder)
    if found := shutil.which("pg_ctl"):
        return Path(found).parent
    installed = Path(os.environ.get("ProgramFiles", r"C:\Program Files"), "PostgreSQL").glob("*/bin/pg_ctl.exe")
    versions = sorted((p.parent for p in installed), key=lambda p: float(p.parent.name))
    if not versions:
        raise RuntimeError("PostgreSQL was not found. Install it, or set PUPPET_PG_BIN to its bin folder.")
    return versions[-1]


class Cluster:
    def __init__(self, data_dir: Path, port: int):
        self.data_dir, self.port = Path(data_dir), port
        self._bin = find_bin()
        # ponytail: protected only by the user's folder permissions. Document 10 asks for
        # Windows data protection, which is needed before this is given to users.
        self._secrets = self.data_dir.parent / f"{self.data_dir.name}.secrets.json"

    def start(self) -> None:
        if not (self.data_dir / "PG_VERSION").exists():
            self._create()
        (self.data_dir / "puppet.conf").write_text(CONFIG.format(port=self.port))
        if not self.running():
            # Output goes to a file: a captured pipe would be inherited by the server and never close.
            self._run("pg_ctl", "start", "-w", "-D", self.data_dir, "-l", self.data_dir / "server.log")

    def stop(self) -> None:
        if self.running():
            self._run("pg_ctl", "stop", "-w", "-m", "fast", "-D", self.data_dir)

    def running(self) -> bool:
        return self._run("pg_ctl", "status", "-D", self.data_dir, check=False) == 0

    @property
    def app_password(self) -> str:
        return self._passwords()["app"]

    @property
    def admin_dsn(self) -> str:
        return self._dsn(ADMIN, self._passwords()["admin"])

    @property
    def app_dsn(self) -> str:
        return self._dsn(APP, self.app_password)

    def _dsn(self, user: str, password: str) -> str:
        return f"host=127.0.0.1 port={self.port} dbname=postgres user={user} password={password} connect_timeout=5"

    def _passwords(self) -> dict:
        return json.loads(self._secrets.read_text())

    def _create(self) -> None:
        self.data_dir.parent.mkdir(parents=True, exist_ok=True)
        passwords = {"admin": secrets.token_urlsafe(32), "app": secrets.token_urlsafe(32)}
        self._secrets.write_text(json.dumps(passwords))
        with tempfile.TemporaryDirectory() as folder:
            pwfile = Path(folder, "pw")
            pwfile.write_text(passwords["admin"])
            self._run("initdb", "-D", self.data_dir, "-U", ADMIN, "--pwfile", pwfile,
                      "--auth=scram-sha-256", "--encoding=UTF8", "--locale=C")
        with (self.data_dir / "postgresql.conf").open("a") as f:
            f.write("\ninclude 'puppet.conf'\n")

    def _run(self, program: str, *args, check: bool = True) -> int:
        code = subprocess.run(
            [str(self._bin / program), *map(str, args)],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),  # Ctrl+C must not reach the database
        ).returncode
        if check and code:
            raise RuntimeError(f"{program} failed with code {code}. See {self.data_dir / 'server.log'}")
        return code
