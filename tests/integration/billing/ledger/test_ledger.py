# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/ledger/test_ledger.py
# Responsibility:   Implements test_ledger.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Księga kredytów na PostgreSQL: przydziały, idempotencja, saldo bez zejścia poniżej zera."""

import uuid

import pytest
from nexus_billing.credits import grants, ledger
from nexus_billing.credits.ledger import (
    InsufficientBalanceError,
    KeyReuseError,
    Posting,
    Reason,
    book,
)
from postgres_cluster import Cluster
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncEngine

pytestmark = pytest.mark.postgres


async def balance_row(engine: AsyncEngine, account: uuid.UUID) -> tuple[int, int, int]:
    async with engine.connect() as connection:
        row = await connection.execute(
            text(
                "SELECT balance, granted, used FROM credit_balances"
                " WHERE billing_account_sub = :account"
            ),
            {"account": account},
        )
        balance, granted, used = row.one()
        return balance, granted, used


async def entry_count(engine: AsyncEngine, account: uuid.UUID) -> int:
    async with engine.connect() as connection:
        result = await connection.execute(
            text("SELECT count(*) FROM credit_ledger WHERE billing_account_sub = :account"),
            {"account": account},
        )
        return int(result.scalar_one())


async def test_plan_grant_is_idempotent_by_invoice(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    for expected_replay in (False, True, True):
        async with ledger_engine.begin() as connection:
            entry = await grants.grant_plan(
                connection, account, credits_per_period=4000, invoice_id="in_1", plan_code="premium"
            )
        assert entry is not None
        assert entry.replayed is expected_replay
    assert await balance_row(ledger_engine, account) == (4000, 4000, 0)
    assert await entry_count(ledger_engine, account) == 1


async def test_plan_without_credits_books_nothing(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    async with ledger_engine.begin() as connection:
        for credits in (None, 0):
            assert (
                await grants.grant_plan(
                    connection,
                    account,
                    credits_per_period=credits,
                    invoice_id="in_2",
                    plan_code="standard",
                )
                is None
            )
    assert await entry_count(ledger_engine, account) == 0


async def test_reason_start_is_rejected_by_schema(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    with pytest.raises(DBAPIError, match="credit_ledger_reason"):
        async with ledger_engine.begin() as connection:
            await connection.execute(
                text(
                    "INSERT INTO credit_ledger (id, billing_account_sub, delta, balance_after, reason,"
                    " description) VALUES (gen_random_uuid(), :account, 1, 1, 'start', 'x')"
                ),
                {"account": account},
            )


async def test_renewal_is_capped_at_two_periods(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    amounts = []
    for number in range(4):
        async with ledger_engine.begin() as connection:
            entry = await grants.grant_renewal(
                connection,
                account,
                credits_per_period=100,
                invoice_id=f"in_cap_{number}",
                plan_code="premium",
            )
        assert entry is not None
        amounts.append(entry.delta)
    assert amounts == [100, 100, 0, 0]
    assert (await balance_row(ledger_engine, account))[0] == 200


async def test_renewal_without_cap_accumulates(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    for number in range(3):
        async with ledger_engine.begin() as connection:
            await grants.grant_renewal(
                connection, account, credits_per_period=100, invoice_id=f"in_free_{number}",
                plan_code="premium", cap_periods=None,
            )  # fmt: skip
    assert (await balance_row(ledger_engine, account))[0] == 300


async def test_top_up_converts_amount_and_is_idempotent(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    for _ in range(2):
        async with ledger_engine.begin() as connection:
            entry = await grants.grant_top_up(
                connection, account, amount_minor=1999, checkout_session_id="cs_1"
            )
    assert entry.delta == 599
    assert (await balance_row(ledger_engine, account))[0] == 599


def test_top_up_rejects_non_positive_amount() -> None:
    with pytest.raises(ValueError, match="dodatnia"):
        grants.top_up_credits(0)


async def test_opening_balance_is_single_per_account(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    async with ledger_engine.begin() as connection:
        first = await grants.grant_opening_balance(connection, account, balance=250)
    async with ledger_engine.begin() as connection:
        second = await grants.grant_opening_balance(connection, account, balance=999)
    assert (first.replayed, second.replayed, second.id) == (False, True, first.id)
    assert await balance_row(ledger_engine, account) == (250, 250, 0)


async def test_charge_beyond_balance_is_rejected_without_booking(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    async with ledger_engine.begin() as connection:
        await grants.grant_opening_balance(connection, account, balance=5)
    with pytest.raises(InsufficientBalanceError) as rejected:
        async with ledger_engine.begin() as connection:
            await book(
                connection,
                Posting(account, -8, Reason.CHARGE, "Przebieg", idempotency_key=uuid.uuid4()),
            )
    assert (rejected.value.requested, rejected.value.balance) == (8, 5)
    assert await balance_row(ledger_engine, account) == (5, 5, 0)
    assert await entry_count(ledger_engine, account) == 1


async def test_balance_is_never_negative(ledger_engine: AsyncEngine, account: uuid.UUID) -> None:
    async with ledger_engine.begin() as connection:
        await grants.grant_opening_balance(connection, account, balance=5)
    async with ledger_engine.begin() as connection:
        await book(connection, Posting(account, -5, Reason.CHARGE, "Przebieg"))
    for reason in (Reason.CHARGE, Reason.CORRECTION):
        with pytest.raises(InsufficientBalanceError):
            async with ledger_engine.begin() as connection:
                await book(connection, Posting(account, -1, reason, "Ponad saldo"))
    assert await balance_row(ledger_engine, account) == (0, 5, 5)
    async with ledger_engine.connect() as connection:
        lowest = await connection.execute(
            text("SELECT min(balance_after) FROM credit_ledger WHERE billing_account_sub = :a"),
            {"a": account},
        )
        assert lowest.scalar_one() == 0


async def test_replayed_charge_is_returned_even_when_balance_dropped_since(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    key = uuid.uuid4()
    async with ledger_engine.begin() as connection:
        await grants.grant_opening_balance(connection, account, balance=5)
    async with ledger_engine.begin() as connection:
        first = await book(
            connection, Posting(account, -5, Reason.CHARGE, "Przebieg", idempotency_key=key)
        )
    async with ledger_engine.begin() as connection:
        again = await book(
            connection, Posting(account, -5, Reason.CHARGE, "Przebieg", idempotency_key=key)
        )
    assert (again.replayed, again.id) == (True, first.id)


async def test_charge_is_idempotent_by_key(ledger_engine: AsyncEngine, account: uuid.UUID) -> None:
    key = uuid.uuid4()
    async with ledger_engine.begin() as connection:
        await grants.grant_opening_balance(connection, account, balance=10)
    for _ in range(3):
        async with ledger_engine.begin() as connection:
            await book(
                connection, Posting(account, -4, Reason.CHARGE, "Przebieg", idempotency_key=key)
            )
    assert (await balance_row(ledger_engine, account))[0] == 6
    assert await entry_count(ledger_engine, account) == 2


async def test_key_of_other_account_is_rejected(ledger_engine: AsyncEngine) -> None:
    first, second = uuid.uuid4(), uuid.uuid4()
    async with ledger_engine.begin() as connection:
        await grants.grant_top_up(
            connection, first, amount_minor=100, checkout_session_id="cs_shared"
        )
    with pytest.raises(KeyReuseError):
        async with ledger_engine.begin() as connection:
            await grants.grant_top_up(
                connection, second, amount_minor=100, checkout_session_id="cs_shared"
            )


def test_application_role_cannot_change_or_delete_entries(migrated: Cluster) -> None:
    for statement in ("UPDATE credit_ledger SET delta = 0", "DELETE FROM credit_ledger"):
        with pytest.raises(Exception, match="permission denied|exit status"):
            migrated.psql(
                "-c", statement, database="nexus_billing_test", role="nexus_billing_test_app"
            )


async def test_settlement_beyond_balance_books_rest_without_debt(
    ledger_engine: AsyncEngine, account: uuid.UUID
) -> None:
    async with ledger_engine.begin() as connection:
        await grants.grant_opening_balance(connection, account, balance=5)
    before = ledger.charge_capped_total
    async with ledger_engine.begin() as connection:
        entry = await book(
            connection, Posting(account, -8, Reason.CHARGE, "Wywołanie API", settlement=True)
        )
    assert (entry.delta, entry.balance_after) == (-5, 0)
    assert ledger.charge_capped_total == before + 1
    assert await balance_row(ledger_engine, account) == (0, 5, 5)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
