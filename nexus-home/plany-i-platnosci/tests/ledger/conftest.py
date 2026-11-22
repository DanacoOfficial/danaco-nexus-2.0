# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Fixtury testów księgi kredytów: silnik roli aplikacji na zmigrowanym klastrze."""

import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from postgres_cluster import Cluster, app_url


@pytest.fixture(scope="session")
def ledger_database_url(migrated: Cluster) -> URL:
    return app_url(migrated)


@pytest_asyncio.fixture
async def ledger_engine(ledger_database_url: URL) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(ledger_database_url, pool_size=10, max_overflow=60)
    yield engine
    await engine.dispose()


@pytest.fixture
def account() -> uuid.UUID:
    return uuid.uuid4()
