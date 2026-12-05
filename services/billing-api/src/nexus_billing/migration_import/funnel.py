# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/migration_import/funnel.py
# Responsibility:   Implements funnel.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Import lejka: konta testowe, źródła wejścia, zdarzenia i parametry marży (`…/import/funnel`)."""

from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from nexus_billing.migration_import.outcome import ImportOutcome, deterministic_id
from nexus_billing.migration_import.schemas import FunnelBatch

ROUTE = "funnel"
EVENT_SOURCE = "nexus-billing/import"

_TEST_ACCOUNT = text(
    """
    INSERT INTO funnel_test_accounts (account_sub, reason, marked_at)
    VALUES (:account_sub, :reason, :marked_at) ON CONFLICT (account_sub) DO NOTHING
    """
)
_ENTRY_SOURCE = text(
    """
    INSERT INTO funnel_entry_sources (account_sub, utm_source, utm_medium, utm_campaign,
                                      utm_content, utm_term, entry_page, referrer_domain, cta,
                                      saved_at)
    VALUES (:account_sub, :utm_source, :utm_medium, :utm_campaign, :utm_content, :utm_term,
            :entry_page, :referrer_domain, :cta, :saved_at)
    ON CONFLICT (account_sub) DO NOTHING
    """
)
_EVENT = text(
    """
    INSERT INTO funnel_events (id, account_sub, kind, type, time, source, plan, tier,
                               amount_minor, currency)
    VALUES (:id, :account_sub, 'internal', :type, :time, :source, :plan, :tier,
            :amount_minor, :currency)
    ON CONFLICT (id) DO NOTHING
    """
)
_MARGIN = text(
    """
    INSERT INTO margin_parameters (name, value, changed_at)
    VALUES (:name, :value, :changed_at)
    ON CONFLICT (name) DO UPDATE SET value = EXCLUDED.value, changed_at = EXCLUDED.changed_at
    WHERE margin_parameters.value IS DISTINCT FROM EXCLUDED.value
    """
)


async def import_funnel(connection: AsyncConnection, batch: FunnelBatch) -> ImportOutcome:
    """Pierwszy zapis wygrywa (konto testowe, źródło wejścia, zdarzenie); parametr marży jest nadpisywany."""
    outcome = ImportOutcome(ROUTE)
    groups = (
        (_TEST_ACCOUNT, [item.model_dump() for item in batch.test_accounts]),
        (_ENTRY_SOURCE, [item.model_dump() for item in batch.entry_sources]),
        (
            _EVENT,
            [
                {
                    **item.model_dump(exclude={"source_id"}),
                    "id": deterministic_id(ROUTE, item.source_id),
                    "source": EVENT_SOURCE,
                }
                for item in batch.events
            ],
        ),
        (_MARGIN, [item.model_dump() for item in batch.margin_parameters]),
    )
    for statement, rows in groups:
        if rows:
            await connection.execute(statement, rows)
            outcome.accepted += len(rows)
    return outcome

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
