# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/support/postgres.py
# Responsibility:   Implements postgres.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Prawdziwy klaster PostgreSQL na gnieździe uniksowym, z możliwością zatrzymania i wznowienia."""

import getpass
import shutil
import socket
import subprocess
import tempfile
import time
from pathlib import Path

import psycopg

INITDB = shutil.which("initdb")
PG_CTL = shutil.which("pg_ctl")


def available() -> bool:
    return INITDB is not None and PG_CTL is not None


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port: int = probe.getsockname()[1]
        return port


class PostgresCluster:
    def __init__(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="nx-chat-pg-"))
        self.port = _free_port()
        self.sockets = self.root / "sockets"
        self.data = self.root / "data"
        self.user = getpass.getuser()

    def start(self) -> None:
        self.sockets.mkdir(exist_ok=True)
        if not self.data.exists():
            subprocess.run(
                [str(INITDB), "-D", str(self.data), "-U", self.user, "-A", "trust", "-E", "UTF8"],
                check=True,
                capture_output=True,
            )
        options = (
            f"-c port={self.port} -c listen_addresses= -c unix_socket_directories={self.sockets}"
        )
        subprocess.run(
            [
                str(PG_CTL),
                "-D",
                str(self.data),
                "-o",
                options,
                "-w",
                "-l",
                str(self.root / "log"),
                "start",
            ],
            check=True,
            capture_output=True,
        )

    def stop(self) -> None:
        subprocess.run(
            [str(PG_CTL), "-D", str(self.data), "-m", "immediate", "-w", "stop"],
            check=False,
            capture_output=True,
        )

    def destroy(self) -> None:
        self.stop()
        shutil.rmtree(self.root, ignore_errors=True)

    def dsn(self, database: str) -> str:
        return f"host={self.sockets} port={self.port} user={self.user} dbname={database}"

    def url(self, database: str) -> str:
        return f"postgresql+psycopg://{self.user}@/{database}?host={self.sockets}&port={self.port}"

    def environment(self, database: str) -> dict[str, str]:
        """Funkcja zwraca zmienne `PG*` jak w jednostce migracji."""
        return {
            "PGHOST": str(self.sockets),
            "PGPORT": str(self.port),
            "PGUSER": self.user,
            "PGDATABASE": database,
        }

    def create_database(self) -> str:
        name = f"nexus_chat_{time.monotonic_ns()}"
        with psycopg.connect(self.dsn("postgres"), autocommit=True) as connection:
            connection.execute(f'CREATE DATABASE "{name}"')
        with psycopg.connect(self.dsn(name), autocommit=True) as connection:
            connection.execute("CREATE SCHEMA app")
        return name


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
