"""Fixtury testów aplikacji na PostgreSQL: silnik roli aplikacji i czysta tabela idempotencji."""

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from postgres_cluster import APP_ROLE, DATABASE, ROOT, Cluster


@pytest.fixture
def database_url(migrated: Cluster) -> URL:
    return URL.create(
        "postgresql+asyncpg",
        username=APP_ROLE,
        database=DATABASE,
        port=int(migrated.port),
        query={"host": migrated.socket_dir},
    )


@pytest.fixture
def migrations_directory() -> Path:
    return ROOT / "migrations"


@pytest_asyncio.fixture
async def engine(database_url: URL, migrated: Cluster) -> AsyncIterator[AsyncEngine]:
    migrated.psql("-c", "TRUNCATE idempotency_requests", database=DATABASE)
    engine = create_async_engine(database_url)
    yield engine
    await engine.dispose()
