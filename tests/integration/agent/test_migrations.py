# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/test_migrations.py
# Responsibility:   Implements test_migrations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Migracje Alembic bazy agenta na tymczasowym klastrze PostgreSQL 18.

Schemat PostgreSQL powstaje wyłącznie z migracji; ``Database.create_schema`` sprawdza rewizję,
a ``alembic check`` pilnuje zgodności migracji z modelami ``nexus_agent.db``.
"""

from __future__ import annotations

import asyncio
import os
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest
from nexus_agent.db.core import Database, SchemaNotMigrated, migrations_head

ROOT = Path(__file__).resolve().parents[3]
ALEMBIC_INI = ROOT / "databases" / "migrations" / "agent" / "alembic.ini"
PORT = "55434"


def _program(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        pytest.skip(f"brak programu {name}; test wymaga PostgreSQL 18 w PATH")
    return path


@pytest.fixture(scope="module")
def sockets() -> Iterator[str]:
    initdb, pg_ctl = _program("initdb"), _program("pg_ctl")
    root = Path(tempfile.mkdtemp(prefix="agent-pg-", dir="/tmp"))
    data, socket_dir = root / "data", root / "s"
    socket_dir.mkdir()
    subprocess.run(
        [initdb, "-D", str(data), "-U", "postgres", "--auth=trust", "-E", "UTF8"],
        check=True,
        capture_output=True,
    )
    options = f"-k {socket_dir} -p {PORT} -c listen_addresses=''"
    subprocess.run(
        [
            pg_ctl,
            "-D",
            str(data),
            "-o",
            options,
            "-l",
            str(root / "log"),
            "-w",
            "start",
        ],
        check=True,
        capture_output=True,
    )
    try:
        yield str(socket_dir)
    finally:
        subprocess.run(
            [pg_ctl, "-D", str(data), "-m", "immediate", "stop"], check=False
        )
        shutil.rmtree(root, ignore_errors=True)


def _database(sockets: str, name: str) -> str:
    subprocess.run(
        [
            "psql",
            "-X",
            "-h",
            sockets,
            "-p",
            PORT,
            "-U",
            "postgres",
            "-c",
            f"CREATE DATABASE {name}",
        ],
        check=True,
        capture_output=True,
    )
    return f"postgresql+asyncpg://postgres@/{name}?host={sockets}&port={PORT}"


def _alembic(url: str, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["python", "-m", "alembic", "-c", str(ALEMBIC_INI), *arguments],
        check=False,
        capture_output=True,
        text=True,
        env={**os.environ, "DANACO_NEXUS_2_DATABASE_URL": url},
        cwd=ROOT,
    )


async def _create_schema(url: str) -> None:
    database = Database(url)
    try:
        await database.create_schema()
    finally:
        await database.close()


def test_migrations_match_models_and_roll_back(sockets: str) -> None:
    url = _database(sockets, "agent_migrations")
    for step in (
        ("upgrade", "head"),
        ("check",),
        ("downgrade", "base"),
        ("upgrade", "head"),
    ):
        result = _alembic(url, *step)
        assert result.returncode == 0, f"{step}: {result.stdout}{result.stderr}"
    asyncio.run(_create_schema(url))


def test_unmigrated_postgres_database_is_refused(sockets: str) -> None:
    url = _database(sockets, "agent_empty")
    with pytest.raises(SchemaNotMigrated, match=migrations_head() or "0001"):
        asyncio.run(_create_schema(url))
    result = _alembic(url, "current")
    assert result.returncode == 0 and "0001" not in result.stdout, (
        "create_schema nie migruje"
    )


def test_head_revision_comes_from_migrations_directory() -> None:
    assert migrations_head() == "0001"


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
