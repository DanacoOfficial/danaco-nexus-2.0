# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/ledger/test_first_use_race.py
# Responsibility:   Implements test_first_use_race.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""K6: równoległe pierwsze operacje świeżego konta nie kończą się błędem ani drugim wierszem salda."""

import asyncio
import uuid

import pytest
from nexus_billing.credits import grants
from nexus_billing.credits.ledger import lock_balance
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

pytestmark = pytest.mark.postgres

PARALLEL_CALLS = 50


async def count(engine: AsyncEngine, table: str, account: uuid.UUID) -> int:
    async with engine.connect() as connection:
        result = await connection.execute(
            text(f"SELECT count(*) FROM {table} WHERE billing_account_sub = :account"),
            {"account": account},
        )
        return int(result.scalar_one())


async def test_fifty_parallel_first_locks_create_one_balance_row(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    async def first_lock() -> int:
        async with ledger_engine.begin() as connection:
            return await lock_balance(connection, account)

    results = await asyncio.gather(
        *(first_lock() for _ in range(PARALLEL_CALLS)), return_exceptions=True
    )
    assert results == [0] * PARALLEL_CALLS
    assert await count(ledger_engine, "credit_balances", account) == 1
    assert await count(ledger_engine, "credit_ledger", account) == 0


async def test_fifty_parallel_plan_grants_of_fresh_premium_account_book_once(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    async def grant() -> bool:
        async with ledger_engine.begin() as connection:
            entry = await grants.grant_plan(
                connection,
                account,
                credits_per_period=4000,
                invoice_id="in_race",
                plan_code="premium",
            )
        assert entry is not None
        return entry.replayed

    results = await asyncio.gather(
        *(grant() for _ in range(PARALLEL_CALLS)), return_exceptions=True
    )
    assert sorted(results, key=bool) == [False] + [True] * (PARALLEL_CALLS - 1)
    assert await count(ledger_engine, "credit_balances", account) == 1
    assert await count(ledger_engine, "credit_ledger", account) == 1
    async with ledger_engine.connect() as connection:
        reasons = await connection.execute(
            text("SELECT DISTINCT reason FROM credit_ledger WHERE billing_account_sub = :a"),
            {"a": account},
        )
        assert [row[0] for row in reasons] == ["plan"]

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
