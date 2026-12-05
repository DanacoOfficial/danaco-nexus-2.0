# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/tests/bus_fixtures.py
# Responsibility:   Implements bus_fixtures.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Prawdziwe instancje Valkey (AOF, `noeviction`) i PostgreSQL 18 na gniazdach uniksowych."""

import getpass
import os
import shutil
import signal
import socket
import subprocess
import tempfile
import time
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
import valkey
from alembic.operations import Operations
from alembic.runtime.migration import MigrationContext
from nexus_api_contracts import outbox_migration
from nexus_events import migrations
from nexus_events.config import EventBusSettings
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url

VALKEY = shutil.which("valkey-server")
INITDB = shutil.which("initdb")
PG_CTL = shutil.which("pg_ctl")


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


class ValkeyInstance:
    def __init__(self, root: Path, acl_file: Path | None = None) -> None:
        self.root = root
        self.socket = str(root / "v.sock")
        self.acl_file = acl_file
        self._process: subprocess.Popen[bytes] | None = None

    def start(self) -> None:
        arguments = [
            VALKEY or "",
            "--port", "0",
            "--unixsocket", self.socket,
            "--unixsocketperm", "700",
            "--dir", str(self.root),
            "--appendonly", "yes",
            "--appendfsync", "everysec",
            "--maxmemory", "256mb",
            "--maxmemory-policy", "noeviction",
            "--save", "",
            "--logfile", str(self.root / "log"),
        ]  # fmt: skip
        if self.acl_file:
            arguments += ["--aclfile", str(self.acl_file)]
        self._process = subprocess.Popen(arguments, stdout=subprocess.DEVNULL)
        for _ in range(400):
            if os.path.exists(self.socket) and self._loaded():
                return
            time.sleep(0.05)
        raise AssertionError("Valkey nie zakończył ładowania danych")

    def _loaded(self) -> bool:
        """Gniazdo pojawia się przed końcem wczytywania AOF; do tego czasu serwer zwraca LOADING."""
        probe = valkey.Valkey(unix_socket_path=self.socket)
        try:
            probe.ping()
        except valkey.exceptions.BusyLoadingError:
            return False
        except valkey.exceptions.ValkeyError:
            return True
        finally:
            probe.close()
        return True

    def stop(self, sig: int = signal.SIGTERM) -> None:
        if self._process is None:
            return
        self._process.send_signal(sig)
        self._process.wait(timeout=30)
        self._process = None
        if os.path.exists(self.socket):
            os.unlink(self.socket)

    def restart(self) -> None:
        self.stop()
        self.start()

    def settings(self, environment: str = "produkcja", **credentials: str) -> EventBusSettings:
        return EventBusSettings(
            environment=environment,
            valkey_socket=self.socket,
            valkey_username=credentials.get("username"),
            valkey_password=credentials.get("password"),
        )


def run_valkey(root: Path, acl_file: Path | None = None) -> Iterator[ValkeyInstance]:
    instance = ValkeyInstance(root, acl_file)
    instance.start()
    try:
        yield instance
    finally:
        instance.stop()


@pytest.fixture
def valkey_instance() -> Iterator[ValkeyInstance]:
    if VALKEY is None:
        pytest.skip("brak valkey-server w PATH")
    root = Path(tempfile.mkdtemp(prefix="nx-vk-"))
    try:
        yield from run_valkey(root)
    finally:
        shutil.rmtree(root, ignore_errors=True)


class PostgresCluster:
    def __init__(self, root: Path, port: int) -> None:
        self.root, self.port = root, port
        self.sockets = root / "sockets"
        self.user = getpass.getuser()

    def dsn(self, database: str) -> str:
        return f"host={self.sockets} port={self.port} user={self.user} dbname={database}"

    def url(self, database: str, driver: str) -> str:
        return f"postgresql+{driver}://{self.user}@/{database}?host={self.sockets}&port={self.port}"

    def create_database(self, name: str) -> None:
        with psycopg.connect(self.dsn("postgres"), autocommit=True) as connection:
            connection.execute(f'CREATE DATABASE "{name}"')
        with psycopg.connect(self.dsn(name), autocommit=True) as connection:
            connection.execute("CREATE SCHEMA app")
        engine = create_engine(self.url(name, "psycopg"))
        with engine.begin() as connection:
            operations = Operations(MigrationContext.configure(connection))
            outbox_migration.upgrade(operations)
            migrations.upgrade(operations)
        engine.dispose()


@pytest.fixture(scope="session")
def postgres_cluster() -> Iterator[PostgresCluster]:
    if INITDB is None or PG_CTL is None:
        pytest.skip("brak initdb i pg_ctl w PATH")
    root = Path(tempfile.mkdtemp(prefix="nx-pg-"))
    cluster = PostgresCluster(root, _free_port())
    cluster.sockets.mkdir()
    data = root / "data"
    subprocess.run(
        [INITDB, "-D", str(data), "-U", cluster.user, "-A", "trust", "-E", "UTF8"],
        check=True,
        capture_output=True,
    )
    options = (
        f"-c port={cluster.port} -c listen_addresses= -c unix_socket_directories={cluster.sockets}"
    )
    subprocess.run(
        [PG_CTL or "", "-D", str(data), "-o", options, "-w", "-l", str(root / "log"), "start"],
        check=True,
        capture_output=True,
    )
    try:
        yield cluster
    finally:
        subprocess.run([PG_CTL or "", "-D", str(data), "-m", "immediate", "stop"], check=False)
        shutil.rmtree(root, ignore_errors=True)


@pytest.fixture
def database(postgres_cluster: PostgresCluster, request: pytest.FixtureRequest) -> Iterator[str]:
    """Świeża baza ze schematem `app` i tabelami szyny; zwraca adres dla SQLAlchemy asyncio."""
    name = "t" + str(abs(hash(request.node.nodeid)))[:12] + str(time.monotonic_ns())[-6:]
    postgres_cluster.create_database(name)
    yield postgres_cluster.url(name, "psycopg_async")


def sync_url(url: str) -> str:
    return str(make_url(url).set(drivername="postgresql+psycopg"))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
