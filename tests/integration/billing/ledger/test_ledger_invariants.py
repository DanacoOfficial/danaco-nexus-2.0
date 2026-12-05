# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/ledger/test_ledger_invariants.py
# Responsibility:   Implements test_ledger_invariants.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Niezmienniki księgi po dowolnym ciągu operacji (Hypothesis, 500 przykładów, PostgreSQL)."""

import asyncio
import uuid
from typing import Any

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st
from nexus_billing.credits import grants
from nexus_billing.credits.ledger import InsufficientBalanceError, Posting, Reason, book
from sqlalchemy import text
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncConnection, create_async_engine

pytestmark = pytest.mark.postgres

Operation = tuple[Any, ...]

amount = st.integers(min_value=1, max_value=5000)
invoice = st.sampled_from(["in_a", "in_b", "in_c"])
operations = st.lists(
    st.one_of(
        st.tuples(st.just("opening"), st.integers(min_value=0, max_value=5000)),
        st.tuples(st.just("plan"), amount, invoice),
        st.tuples(st.just("renewal"), amount, invoice),
        st.tuples(st.just("top_up"), amount, invoice),
        st.tuples(st.just("charge"), amount),
        st.tuples(st.just("correction"), st.integers(min_value=-5000, max_value=5000)),
    ),
    max_size=25,
)


async def apply(connection: AsyncConnection, account: uuid.UUID, operation: Operation) -> None:
    kind = operation[0]
    if kind == "opening":
        await grants.grant_opening_balance(connection, account, balance=operation[1])
    elif kind == "plan":
        await grants.grant_plan(
            connection,
            account,
            credits_per_period=operation[1],
            invoice_id=f"{account}{operation[2]}",
            plan_code="premium",
        )
    elif kind == "renewal":
        await grants.grant_renewal(
            connection,
            account,
            credits_per_period=operation[1],
            invoice_id=f"{account}r{operation[2]}",
            plan_code="premium",
        )
    elif kind == "top_up":
        await grants.grant_top_up(
            connection,
            account,
            amount_minor=operation[1],
            checkout_session_id=f"{account}c{operation[2]}",
        )
    elif kind == "charge":
        await book(connection, Posting(account, -operation[1], Reason.CHARGE, "Obciążenie"))
    else:
        await book(connection, Posting(account, operation[1], Reason.CORRECTION, "Korekta"))


async def check_invariants(connection: AsyncConnection, account: uuid.UUID) -> None:
    balance = (
        await connection.execute(
            text(
                "SELECT balance, granted, used FROM credit_balances WHERE billing_account_sub = :a"
            ),
            {"a": account},
        )
    ).first()
    entries = (
        await connection.execute(
            text(
                "SELECT delta, balance_after FROM credit_ledger WHERE billing_account_sub = :a"
                " ORDER BY created_at, ctid"
            ),
            {"a": account},
        )
    ).all()
    if balance is None:
        assert entries == []
        return
    current, granted, used = balance
    assert current == sum(delta for delta, _ in entries)
    assert current >= 0
    assert granted - used == current
    running = 0
    for delta, balance_after in entries:
        running += delta
        assert balance_after == running >= 0


async def run_sequence(url: URL, sequence: list[Operation]) -> None:
    engine = create_async_engine(url)
    account = uuid.uuid4()
    try:
        for operation in sequence:
            try:
                async with engine.begin() as connection:
                    await apply(connection, account, operation)
            except InsufficientBalanceError:
                continue
        async with engine.connect() as connection:
            await check_invariants(connection, account)
    finally:
        await engine.dispose()


@settings(
    max_examples=500, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture]
)
@given(sequence=operations)
def test_balance_equals_sum_of_deltas_and_never_negative(
    ledger_database_url: URL, sequence: list[Operation]
) -> None:
    asyncio.run(run_sequence(ledger_database_url, sequence))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
