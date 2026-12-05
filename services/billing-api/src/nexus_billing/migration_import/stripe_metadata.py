# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/migration_import/stripe_metadata.py
# Responsibility:   Implements stripe_metadata.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zapis metadanych `nexus_sub` w obiektach Stripe: `POST …/import/stripe-metadata`."""

from __future__ import annotations

import uuid
from typing import Any

from nexus_api_contracts.problems import ProblemError
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

from nexus_billing.stripe.client import StripeClient

SOURCE = "nexus-billing"
RESULT_NO_OBJECTS = "no_stripe_objects"
RESULT_PLANNED = "planned"
RESULT_UPDATED = "updated"

_SELECT = text(
    """
    SELECT customers.account_sub, customers.stripe_customer_id,
           subscriptions.stripe_subscription_id, subscriptions.plan_code, subscriptions.period
    FROM stripe_customers AS customers
    LEFT JOIN subscriptions ON subscriptions.account_sub = customers.account_sub
    WHERE customers.account_sub = ANY(:subs)
    """
)


def idempotency_key(stripe_id: str) -> str:
    return f"nexus-migracja-{stripe_id}"


def _subscription_metadata(sub: str, plan_code: str, period: str | None) -> dict[str, str]:
    metadata = {"nexus_sub": sub, "nexus_plan_code": plan_code}
    if period:
        metadata["nexus_period"] = period
    return metadata


async def _apply(client: StripeClient, row: Any) -> list[str]:
    sub = str(row.account_sub)
    touched: list[str] = []
    if row.stripe_customer_id:
        await client.update_customer(
            row.stripe_customer_id,
            metadata={"nexus_sub": sub, "nexus_source": SOURCE},
            idempotency_key=idempotency_key(row.stripe_customer_id),
        )
        touched.append(row.stripe_customer_id)
    if row.stripe_subscription_id:
        await client.update_subscription(
            row.stripe_subscription_id,
            {"metadata": _subscription_metadata(sub, row.plan_code, row.period)},
            idempotency_key=idempotency_key(row.stripe_subscription_id),
        )
        touched.append(row.stripe_subscription_id)
    return touched


async def write_metadata(
    engine: AsyncEngine,
    client: StripeClient | None,
    accounts: list[uuid.UUID],
    *,
    dry_run: bool,
) -> dict[str, Any]:
    """Funkcja zwraca raport bez danych osobowych: identyfikatory Stripe, `sub` i wynik na konto."""
    async with engine.connect() as connection:
        rows = {
            row.account_sub: row for row in await connection.execute(_SELECT, {"subs": accounts})
        }
    if not dry_run and client is None and any(_has_objects(row) for row in rows.values()):
        raise ProblemError("service-unavailable", "Brak połączenia ze Stripe.", dependency="stripe")
    report = []
    for account in accounts:
        row = rows.get(account)
        if row is None or not _has_objects(row):
            report.append({"account_sub": str(account), "result": RESULT_NO_OBJECTS})
        elif dry_run or client is None:
            report.append(_entry(row, RESULT_PLANNED, _object_ids(row)))
        else:
            report.append(_entry(row, RESULT_UPDATED, await _apply(client, row)))
    return {"dry_run": dry_run, "accounts": report}


def _has_objects(row: Any) -> bool:
    return bool(row.stripe_customer_id or row.stripe_subscription_id)


def _object_ids(row: Any) -> list[str]:
    return [value for value in (row.stripe_customer_id, row.stripe_subscription_id) if value]


def _entry(row: Any, result: str, stripe_ids: list[str]) -> dict[str, Any]:
    return {"account_sub": str(row.account_sub), "stripe_ids": stripe_ids, "result": result}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
