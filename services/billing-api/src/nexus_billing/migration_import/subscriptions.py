# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/migration_import/subscriptions.py
# Responsibility:   Implements subscriptions.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Import subskrypcji i klientów Stripe: `POST …/import/subscriptions`, klucz idempotencji `account_sub`."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

from nexus_billing.migration_import.outcome import (
    ImportOutcome,
    deterministic_id,
    existing_accounts,
    integrity_reason,
)
from nexus_billing.migration_import.schemas import SubscriptionRecord

ROUTE = "subscriptions"
REASON_ORPHANED = "orphaned"
REASON_NONE = "none"

_UPSERT_CUSTOMER = text(
    """
    INSERT INTO stripe_customers (account_sub, stripe_customer_id, legacy_reference)
    VALUES (:account_sub, :stripe_customer_id, :legacy_reference)
    ON CONFLICT (account_sub) DO UPDATE SET
        stripe_customer_id = EXCLUDED.stripe_customer_id,
        legacy_reference = EXCLUDED.legacy_reference,
        updated_at = now()
    WHERE (stripe_customers.stripe_customer_id, stripe_customers.legacy_reference)
          IS DISTINCT FROM (EXCLUDED.stripe_customer_id, EXCLUDED.legacy_reference)
    """
)
_UPSERT_SUBSCRIPTION = text(
    """
    INSERT INTO subscriptions (id, account_sub, source, stripe_subscription_id, plan_code, period,
                               status, current_period_start, current_period_end,
                               cancel_at_period_end, coupon_code, last_event_at)
    VALUES (:id, :account_sub, :source, :stripe_subscription_id, :plan_code, :period,
            :status, :current_period_start, :current_period_end,
            :cancel_at_period_end, :coupon_code, :last_event_at)
    ON CONFLICT (account_sub) DO UPDATE SET
        source = EXCLUDED.source,
        stripe_subscription_id = EXCLUDED.stripe_subscription_id,
        plan_code = EXCLUDED.plan_code,
        period = EXCLUDED.period,
        status = EXCLUDED.status,
        current_period_start = EXCLUDED.current_period_start,
        current_period_end = EXCLUDED.current_period_end,
        cancel_at_period_end = EXCLUDED.cancel_at_period_end,
        coupon_code = EXCLUDED.coupon_code,
        last_event_at = EXCLUDED.last_event_at,
        updated_at = now()
    WHERE (subscriptions.source, subscriptions.stripe_subscription_id, subscriptions.plan_code,
           subscriptions.period, subscriptions.status, subscriptions.current_period_start,
           subscriptions.current_period_end, subscriptions.cancel_at_period_end,
           subscriptions.coupon_code, subscriptions.last_event_at)
          IS DISTINCT FROM
          (EXCLUDED.source, EXCLUDED.stripe_subscription_id, EXCLUDED.plan_code, EXCLUDED.period,
           EXCLUDED.status, EXCLUDED.current_period_start, EXCLUDED.current_period_end,
           EXCLUDED.cancel_at_period_end, EXCLUDED.coupon_code, EXCLUDED.last_event_at)
    """
)


def _is_free_account(item: SubscriptionRecord) -> bool:
    """Brak płatnej subskrypcji: konto Free, dla którego wiersz subskrypcji nie powstaje."""
    return item.status == "none" and item.stripe_subscription_id is None


async def _write(connection: AsyncConnection, item: SubscriptionRecord) -> None:
    values = item.model_dump()
    await connection.execute(_UPSERT_CUSTOMER, values)
    await connection.execute(
        _UPSERT_SUBSCRIPTION, {**values, "id": deterministic_id(ROUTE, str(item.account_sub))}
    )


async def import_subscriptions(
    connection: AsyncConnection, items: list[SubscriptionRecord]
) -> ImportOutcome:
    outcome = ImportOutcome(ROUTE)
    known = await existing_accounts(connection, [item.account_sub for item in items])
    for item in items:
        source_id = str(item.account_sub)
        if item.account_sub not in known:
            await outcome.skip(connection, source_id, REASON_ORPHANED)
        elif _is_free_account(item):
            await outcome.skip(connection, source_id, REASON_NONE)
        else:
            try:
                async with connection.begin_nested():
                    await _write(connection, item)
            except IntegrityError as error:
                outcome.error(source_id, integrity_reason(error))
            else:
                outcome.accepted += 1
    return outcome

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
