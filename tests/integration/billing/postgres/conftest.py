# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/postgres/conftest.py
# Responsibility:   Implements conftest.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Fixtury testów aplikacji na PostgreSQL: silnik roli aplikacji i czysta tabela idempotencji."""

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
import pytest_asyncio
from postgres_cluster import APP_ROLE, DATABASE, ROOT, Cluster
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

DATA_TABLES = (
    "idempotency_requests", "import_skipped_records", "stripe_customers", "subscriptions",
    "credit_balances", "credit_ledger", "credit_ledger_history", "credit_reservations",
    "account_projection", "stripe_events", "funnel_test_accounts", "funnel_entry_sources",
    "funnel_events", "margin_parameters", "subject_entitlements",
)  # fmt: skip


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
    return ROOT / "databases" / "migrations" / "billing"


@pytest_asyncio.fixture
async def engine(database_url: URL, migrated: Cluster) -> AsyncIterator[AsyncEngine]:
    migrated.psql("-c", f"TRUNCATE {', '.join(DATA_TABLES)} CASCADE", database=DATABASE)
    engine = create_async_engine(database_url)
    yield engine
    await engine.dispose()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
