# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/ledger/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Fixtury testów księgi kredytów: silnik roli aplikacji na zmigrowanym klastrze."""

import uuid
from collections.abc import AsyncIterator

import pytest
import pytest_asyncio
from postgres_cluster import Cluster, app_url
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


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

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
