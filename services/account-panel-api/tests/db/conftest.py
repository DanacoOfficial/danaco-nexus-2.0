# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/tests/db/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tymczasowy klaster PostgreSQL 18 na gnieździe uniksowym i czyste bazy z rolami z deploy/postgres."""

import itertools
import os
import shutil
import subprocess
import tempfile
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]
ROLES_SQL = REPOSITORY_ROOT / "deploy" / "home" / "postgres" / "roles.sql"
ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"
APP_ROLE = "nexus_home_app"
MIGRATOR_ROLE = "nexus_home_migrator"
PORT = "55434"


@dataclass(frozen=True)
class Cluster:
    socket_dir: str

    def run(self, role: str, database: str, *arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["psql", "-X", "-v", "ON_ERROR_STOP=1", "-h", self.socket_dir, "-p", PORT,
             "-U", role, "-d", database, "-At", *arguments],
            check=False, capture_output=True, text=True,
        )  # fmt: skip

    def query(self, sql: str, *, database: str = "postgres", role: str = "postgres") -> str:
        result = self.run(role, database, "-c", sql)
        assert result.returncode == 0, result.stderr
        return result.stdout.strip()

    def create_roles_and_database(self, database: str) -> None:
        result = self.run(
            "postgres", "postgres",
            "-v", f"database={database}", "-v", f"app_role={APP_ROLE}",
            "-v", f"migrator_role={MIGRATOR_ROLE}", "-f", str(ROLES_SQL),
        )  # fmt: skip
        assert result.returncode == 0, result.stderr

    def app_url(self, database: str) -> str:
        return f"postgresql+asyncpg://{APP_ROLE}@/{database}?host={self.socket_dir}&port={PORT}"

    def migrator_url(self, database: str) -> str:
        return (
            f"postgresql+asyncpg://{MIGRATOR_ROLE}@/{database}?host={self.socket_dir}&port={PORT}"
        )


@dataclass(frozen=True)
class Database:
    cluster: Cluster
    name: str

    def alembic(self, action: str, revision: str) -> None:
        config = Config(str(ALEMBIC_INI))
        config.set_main_option("sqlalchemy.url", self.cluster.migrator_url(self.name))
        getattr(command, action)(config, revision)

    def query(self, sql: str, role: str = "postgres") -> str:
        return self.cluster.query(sql, database=self.name, role=role)

    def failure(self, sql: str, role: str) -> str:
        """Komunikat błędu polecenia, które baza ma odrzucić; test kończy się, gdy polecenie przeszło."""
        result = self.cluster.run(role, self.name, "-c", sql)
        assert result.returncode != 0, f"Polecenie przeszło, a miało zostać odrzucone: {sql}"
        return result.stderr


@pytest.fixture(scope="session")
def cluster() -> Iterator[Cluster]:
    initdb, pg_ctl = shutil.which("initdb"), shutil.which("pg_ctl")
    if initdb is None or pg_ctl is None:
        pytest.fail("Brak initdb albo pg_ctl w PATH; testy bazy wymagają PostgreSQL 18.")
    root = Path(tempfile.mkdtemp(prefix="home-pg-", dir=os.environ.get("TMPDIR")))
    data, sockets = root / "data", root / "socket"
    sockets.mkdir()
    subprocess.run(
        [initdb, "-D", str(data), "-U", "postgres", "--auth=trust", "-E", "UTF8"],
        check=True, capture_output=True,
    )  # fmt: skip
    options = f"-k {sockets} -p {PORT} -c listen_addresses=''"
    subprocess.run(
        [pg_ctl, "-D", str(data), "-o", options, "-l", str(root / "log"), "-w", "start"],
        check=True, capture_output=True,
    )  # fmt: skip
    yield Cluster(str(sockets))
    subprocess.run([pg_ctl, "-D", str(data), "-m", "immediate", "stop"], check=False)
    shutil.rmtree(root, ignore_errors=True)


@pytest.fixture
def new_database(cluster: Cluster) -> Iterator[Callable[[str | None], Database]]:
    """Fabryka pustych baz z rolami; wszystkie powstałe bazy znikają po teście."""
    counter = itertools.count()
    created: list[str] = []

    def create(name: str | None = None) -> Database:
        database = name or f"nexus_home_t{os.getpid()}_{next(counter)}"
        cluster.create_roles_and_database(database)
        created.append(database)
        return Database(cluster, database)

    yield create
    for database in created:
        cluster.query(f'DROP DATABASE IF EXISTS "{database}" WITH (FORCE)')


@pytest.fixture
def database(new_database: Callable[[str | None], Database]) -> Database:
    return new_database(None)


@pytest.fixture
def migrated(database: Database) -> Database:
    database.alembic("upgrade", "head")
    return database

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
