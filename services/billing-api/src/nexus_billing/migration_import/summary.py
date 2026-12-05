# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/migration_import/summary.py
# Responsibility:   Implements summary.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Liczności i sumy po imporcie: `GET …/import/summary` (raport zgodności migracji)."""

from __future__ import annotations

import hashlib
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncConnection

from nexus_billing.migration_import.credits import HISTORY_SOURCE

_SKIPPED = text(
    """
    SELECT route, reason, count(*) AS records, COALESCE(sum(amount), 0)::bigint AS amount
    FROM import_skipped_records GROUP BY route, reason ORDER BY route, reason
    """
)
_SUBSCRIPTIONS = text(
    "SELECT plan_code, status, count(*) AS records FROM subscriptions GROUP BY plan_code, status"
)
_BALANCES = text(
    """
    SELECT count(*) AS accounts, COALESCE(sum(balance), 0)::bigint AS balance_sum
    FROM credit_balances
    """
)
_OPENING = text(
    """
    SELECT count(*) AS entries, COALESCE(sum(delta), 0)::bigint AS delta_sum
    FROM credit_ledger WHERE reason = 'opening_balance' AND ref_type = 'migration'
    """
)
_UNBALANCED = text(
    """
    SELECT count(*) FROM credit_balances AS balances
    WHERE balances.balance <> COALESCE(
        (SELECT sum(delta) FROM credit_ledger
         WHERE billing_account_sub = balances.billing_account_sub), 0)
    """
)
_HISTORY = text(
    """
    SELECT source_id, delta FROM credit_ledger_history WHERE source = :source ORDER BY source_id
    """
)
_COUNTS = {
    "stripe_events": "SELECT count(*) FROM stripe_events WHERE source = 'import'",
    "funnel_test_accounts": "SELECT count(*) FROM funnel_test_accounts",
    "funnel_entry_sources": "SELECT count(*) FROM funnel_entry_sources",
    "funnel_events": "SELECT count(*) FROM funnel_events",
    "margin_parameters": "SELECT count(*) FROM margin_parameters",
}


def history_digest(rows: list[tuple[str, int]]) -> str:
    """Funkcja zwraca skrót sha256 wierszy `<source_id>:<delta>\\n` posortowanych po `source_id`
    jako tekście."""
    payload = "".join(f"{source_id}:{delta}\n" for source_id, delta in sorted(rows))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


async def build_summary(connection: AsyncConnection) -> dict[str, Any]:
    skipped: dict[str, dict[str, dict[str, int]]] = {}
    for row in await connection.execute(_SKIPPED):
        skipped.setdefault(row.route, {})[row.reason] = {
            "records": row.records,
            "amount": row.amount,
        }
    subscriptions = [
        {"plan_code": row.plan_code, "status": row.status, "records": row.records}
        for row in await connection.execute(_SUBSCRIPTIONS)
    ]
    balances = (await connection.execute(_BALANCES)).one()
    opening = (await connection.execute(_OPENING)).one()
    history = [
        (row.source_id, row.delta)
        for row in await connection.execute(_HISTORY, {"source": HISTORY_SOURCE})
    ]
    return {
        "subscriptions": subscriptions,
        "credit_balances": {
            "accounts": balances.accounts,
            "balance_sum": balances.balance_sum,
            "unbalanced_accounts": (await connection.execute(_UNBALANCED)).scalar_one(),
        },
        "opening_balances": {"entries": opening.entries, "delta_sum": opening.delta_sum},
        "ledger_history": {
            "rows": len(history),
            "delta_sum": sum(delta for _, delta in history),
            "sha256": history_digest(history),
        },
        "skipped": skipped,
        **{
            name: (await connection.execute(text(query))).scalar_one()
            for name, query in _COUNTS.items()
        },
    }

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
