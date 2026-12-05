# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/video/db/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
from __future__ import annotations

import shutil
import socket
import subprocess
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine, make_url

START_TIMEOUT_SECONDS = 60
ROLE = "video_test"
MIGRATIONS_DIRECTORY = Path(__file__).resolve().parents[5] / "databases" / "migrations" / "ai" / "video"


def _binary(name: str) -> str:
    found = shutil.which(name)
    if found is None:
        pytest.fail(f"Brak programu {name} w PATH; testy bazy wymagają PostgreSQL.")
    return found


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _run(command: list[str]) -> None:
    subprocess.run(command, check=True, capture_output=True, timeout=START_TIMEOUT_SECONDS)


@contextmanager
def postgres_cluster(directory: Path) -> Iterator[str]:
    """Uruchamia klaster i zwraca adres SQLAlchemy do bazy `postgres`."""
    data, sockets, port = directory / "data", directory / "sock", _free_port()
    sockets.mkdir()
    _run([_binary("initdb"), "-D", str(data), "-U", ROLE, "-A", "trust", "-E", "UTF8"])
    options = f"-c listen_addresses= -c unix_socket_directories={sockets} -p {port}"
    log = directory / "postgres.log"
    _run([_binary("pg_ctl"), "-D", str(data), "-l", str(log), "-o", options, "-w", "start"])
    try:
        yield f"postgresql+psycopg://{ROLE}@/postgres?host={sockets}&port={port}"
    finally:
        _run([_binary("pg_ctl"), "-D", str(data), "-m", "immediate", "stop"])


@pytest.fixture(scope="session")
def cluster_url(tmp_path_factory: pytest.TempPathFactory) -> Iterator[str]:
    with postgres_cluster(tmp_path_factory.mktemp("postgres")) as url:
        yield url


@pytest.fixture
def database_url(cluster_url: str) -> Iterator[str]:
    """Fixture zwraca czystą bazę na jeden test."""
    name = f"video_{uuid.uuid4().hex}"
    admin = create_engine(cluster_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        connection.execute(text(f"CREATE DATABASE {name}"))
    try:
        yield make_url(cluster_url).set(database=name).render_as_string(hide_password=False)
    finally:
        with admin.connect() as connection:
            connection.execute(text(f"DROP DATABASE {name} WITH (FORCE)"))
        admin.dispose()


@pytest.fixture
def alembic_config(database_url: str) -> Config:
    config = Config(str(MIGRATIONS_DIRECTORY / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    return config


@pytest.fixture
def engine(database_url: str) -> Iterator[Engine]:
    created = create_engine(database_url)
    yield created
    created.dispose()


@pytest.fixture
def migrated(alembic_config: Config, engine: Engine) -> Engine:
    command.upgrade(alembic_config, "head")
    return engine


@pytest.fixture
def insert(migrated: Engine) -> Callable[..., Any]:
    """Wstawia wiersz do `schema.table` i zwraca wartość kolumny `returning` (domyślnie None)."""

    def _insert(table: str, returning: str | None = None, **values: Any) -> Any:
        columns = ", ".join(values)
        placeholders = ", ".join(f":{name}" for name in values)
        suffix = f" RETURNING {returning}" if returning else ""
        with migrated.begin() as connection:
            row = connection.execute(
                text(f"INSERT INTO {table} ({columns}) VALUES ({placeholders}){suffix}"), values
            )
            return row.scalar_one() if returning else None

    return _insert


@pytest.fixture
def index_definitions(migrated: Engine) -> Callable[[str, str], dict[str, str]]:
    def _definitions(schema: str, table: str) -> dict[str, str]:
        query = text(
            "SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = :s AND tablename = :t"
        )
        with migrated.connect() as connection:
            return {n: d for n, d in connection.execute(query, {"s": schema, "t": table})}

    return _definitions

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
