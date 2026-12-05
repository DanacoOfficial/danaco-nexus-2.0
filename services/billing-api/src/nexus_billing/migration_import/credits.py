# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/migration_import/credits.py
# Responsibility:   Implements credits.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Import kredytów: salda otwarcia (`credit-opening-balances`) i historia ruchów (`credit-ledger-history`)."""

from __future__ import annotations

import json

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from nexus_billing.migration_import.outcome import (
    ImportOutcome,
    deterministic_id,
    existing_accounts,
    integrity_reason,
)
from nexus_billing.migration_import.schemas import LedgerHistoryRecord, OpeningBalanceRecord

BALANCES_ROUTE = "credit-opening-balances"
HISTORY_ROUTE = "credit-ledger-history"
HISTORY_SOURCE = "nexus-ai"
OPENING_DESCRIPTION = "Bilans otwarcia przeniesiony z Nexus AI"

_SELECT_BALANCE = text(
    """
    SELECT balance, granted, used FROM credit_balances WHERE billing_account_sub = :sub
    """
)
_INSERT_BALANCE = text(
    """
    INSERT INTO credit_balances (billing_account_sub, balance, granted, used)
    VALUES (:sub, :balance, :granted, :used)
    """
)
_INSERT_OPENING_ENTRY = text(
    """
    INSERT INTO credit_ledger (id, billing_account_sub, delta, balance_after, reason, description,
                               ref_type, idempotency_key, details)
    VALUES (:id, :sub, :balance, :balance, 'opening_balance', :description, 'migration',
            :id, CAST(:details AS jsonb))
    """
)
_INSERT_HISTORY = text(
    """
    INSERT INTO credit_ledger_history (id, billing_account_sub, delta, balance_after, reason,
                                       description, ref_id, stripe_key, source, source_id, created_at)
    VALUES (:id, :sub, :delta, :balance_after, :reason, :description, :run_id, :stripe_key,
            :source, :source_id, :created_at)
    ON CONFLICT (source, source_id) DO NOTHING
    RETURNING id
    """
)
_SELECT_HISTORY = text(
    """
    SELECT billing_account_sub, delta, balance_after FROM credit_ledger_history
    WHERE source = :source AND source_id = :source_id
    """
)


async def _import_balance(
    connection: AsyncConnection, item: OpeningBalanceRecord, outcome: ImportOutcome
) -> None:
    source_id = str(item.billing_account_sub)
    if item.source_balance_after_last != item.balance:
        outcome.error(source_id, "ledger_inconsistent")
        return
    current = (await connection.execute(_SELECT_BALANCE, {"sub": source_id})).first()
    if current is not None:
        if (current.balance, current.granted, current.used) == (
            item.balance, item.granted, item.used,
        ):  # fmt: skip
            outcome.accepted += 1
        else:
            outcome.error(source_id, "balance_exists_different")
        return
    entry_id = deterministic_id(BALANCES_ROUTE, source_id)
    details = json.dumps({"source_balance_after_last": item.source_balance_after_last})
    await connection.execute(
        _INSERT_BALANCE,
        {"sub": source_id, "balance": item.balance, "granted": item.granted, "used": item.used},
    )
    await connection.execute(
        _INSERT_OPENING_ENTRY,
        {
            "id": entry_id,
            "sub": source_id,
            "balance": item.balance,
            "description": OPENING_DESCRIPTION,
            "details": details,
        },
    )
    outcome.accepted += 1


async def import_opening_balances(
    connection: AsyncConnection, items: list[OpeningBalanceRecord]
) -> ImportOutcome:
    outcome = ImportOutcome(BALANCES_ROUTE)
    known = await existing_accounts(connection, [item.billing_account_sub for item in items])
    for item in items:
        if item.billing_account_sub not in known:
            await outcome.skip(connection, str(item.billing_account_sub), "orphaned", item.balance)
            continue
        try:
            async with connection.begin_nested():
                await _import_balance(connection, item, outcome)
        except IntegrityError as error:
            outcome.error(str(item.billing_account_sub), integrity_reason(error))
    return outcome


async def _import_history_row(
    connection: AsyncConnection, item: LedgerHistoryRecord, outcome: ImportOutcome
) -> None:
    parameters = {
        "id": deterministic_id(HISTORY_ROUTE, item.source_id),
        "sub": str(item.billing_account_sub),
        "delta": item.delta,
        "balance_after": item.balance_after,
        "reason": item.reason,
        "description": item.description,
        "run_id": item.run_id,
        "stripe_key": item.stripe_key,
        "source": HISTORY_SOURCE,
        "source_id": item.source_id,
        "created_at": item.created_at,
    }
    if (await connection.execute(_INSERT_HISTORY, parameters)).first() is not None:
        outcome.accepted += 1
        return
    stored = (
        await connection.execute(
            _SELECT_HISTORY, {"source": HISTORY_SOURCE, "source_id": item.source_id}
        )
    ).one()
    same = (str(stored.billing_account_sub), stored.delta, stored.balance_after) == (
        parameters["sub"], item.delta, item.balance_after,
    )  # fmt: skip
    if same:
        outcome.accepted += 1
    else:
        outcome.error(item.source_id, "history_exists_different")


async def import_ledger_history(
    connection: AsyncConnection, items: list[LedgerHistoryRecord]
) -> ImportOutcome:
    outcome = ImportOutcome(HISTORY_ROUTE)
    known = await existing_accounts(connection, [item.billing_account_sub for item in items])
    for item in items:
        if item.billing_account_sub not in known:
            await outcome.skip(connection, item.source_id, "orphaned", item.delta)
            continue
        try:
            async with connection.begin_nested():
                await _import_history_row(connection, item, outcome)
        except IntegrityError as error:
            outcome.error(item.source_id, integrity_reason(error))
    return outcome

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
