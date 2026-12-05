# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/migration_import/stripe_events.py
# Responsibility:   Implements stripe_events.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Import dziennika zdarzeń Stripe z ostatnich 90 dni: `POST …/import/stripe-events`, klucz `id`."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from nexus_billing.migration_import.outcome import ImportOutcome
from nexus_billing.migration_import.schemas import StripeEventRecord

ROUTE = "stripe-events"

_INSERT = text(
    """
    INSERT INTO stripe_events (id, type, livemode, source, status, created, received_at,
                               processed_at, next_attempt_at)
    VALUES (:id, :type, :livemode, 'import', :status, :received_at, :received_at,
            :processed_at, :received_at)
    ON CONFLICT (id) DO NOTHING
    """
)


async def import_stripe_events(
    connection: AsyncConnection, items: list[StripeEventRecord]
) -> ImportOutcome:
    """Zdarzenie już zapisane (z importu albo z webhooka) zostaje bez zmian i liczy się jako przyjęte."""
    outcome = ImportOutcome(ROUTE)
    for item in items:
        await connection.execute(_INSERT, item.model_dump())
        outcome.accepted += 1
    return outcome

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
