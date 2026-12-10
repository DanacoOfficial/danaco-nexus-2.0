# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Fixtures testów integracyjnych: prawdziwy PostgreSQL z migracjami Alembic, Valkey i lokalny
wystawca tokenów."""

import subprocess
import sys
from collections.abc import AsyncIterator, Iterator
from pathlib import Path

import httpx
import pytest
import pytest_asyncio

from nexus_chat.app import create_api_app
from nexus_chat.config import Settings
from nexus_chat.runtime import Runtime
from support import postgres, tokens, valkey_instance
from support.http_servers import FakeIdentity
from support.postgres import PostgresCluster
from support.valkey_instance import ValkeyInstance

MIGRATIONS = Path(__file__).resolve().parents[3] / "databases" / "migrations" / "chat"


@pytest.fixture(scope="session")
def postgres_cluster() -> Iterator[PostgresCluster]:
    if not postgres.available():
        pytest.skip("brak initdb i pg_ctl w PATH")
    cluster = PostgresCluster()
    cluster.start()
    yield cluster
    cluster.destroy()


@pytest.fixture(scope="session")
def valkey_server() -> Iterator[ValkeyInstance]:
    if not valkey_instance.available():
        pytest.skip("brak valkey-server w PATH")
    instance = ValkeyInstance()
    instance.start()
    yield instance
    instance.destroy()


@pytest.fixture(scope="session")
def identity() -> Iterator[FakeIdentity]:
    server = FakeIdentity(tokens.JWKS)
    server.server.start()
    yield server
    server.server.stop()


def migrate(cluster: PostgresCluster, database: str) -> None:
    """Funkcja uruchamia prawdziwe polecenie migracji Alembic na świeżej bazie."""
    subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(MIGRATIONS / "alembic.ini"), "upgrade", "head"],
        check=True,
        capture_output=True,
        env={**cluster.environment(database), "PATH": "/usr/bin:/bin"},
    )


@pytest.fixture
def database_name(postgres_cluster: PostgresCluster) -> str:
    name = postgres_cluster.create_database()
    migrate(postgres_cluster, name)
    return name


@pytest.fixture
def environment(
    tmp_path: Path,
    postgres_cluster: PostgresCluster,
    database_name: str,
    valkey_server: ValkeyInstance,
    identity: FakeIdentity,
) -> dict[str, str]:
    database_file = tmp_path / "database-url"
    database_file.write_text(postgres_cluster.url(database_name), encoding="utf-8")
    return {
        "DANACO_NEXUS_2_ENVIRONMENT": "test",
        "DANACO_NEXUS_2_EVENTS_VALKEY_SOCKET": valkey_server.socket,
        "DANACO_NEXUS_2_ISSUER": tokens.ISSUER,
        "DANACO_NEXUS_2_JWKS_URL": f"{identity.server.url}/.well-known/jwks.json",
        "DANACO_NEXUS_2_CHAT_DATABASE_URL_FILE": str(database_file),
        "DANACO_NEXUS_2_CHAT_VERSION": "0.0.0-test",
    }


@pytest_asyncio.fixture
async def runtime(environment: dict[str, str]) -> AsyncIterator[Runtime]:
    resources = Runtime.open(Settings.from_environment(environment))
    yield resources
    await resources.close()


@pytest_asyncio.fixture
async def api(runtime: Runtime) -> AsyncIterator[httpx.AsyncClient]:
    transport = httpx.ASGITransport(app=create_api_app(runtime))
    async with httpx.AsyncClient(transport=transport, base_url="http://chat.test") as client:
        yield client


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
