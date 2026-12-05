# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/migration_import/outcome.py
# Responsibility:   Implements outcome.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wynik jednego wsadu importu: przyjęte, pominięte i odrzucone rekordy."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection

MAX_BATCH = 500
IMPORT_NAMESPACE = uuid.UUID("a3a494d6-b56a-4244-8359-6ab6c1e08136")

_RECORD_SKIP = text(
    """
    INSERT INTO import_skipped_records (route, source_id, reason, amount)
    VALUES (:route, :source_id, :reason, :amount)
    ON CONFLICT (route, source_id) DO UPDATE
        SET reason = EXCLUDED.reason, amount = EXCLUDED.amount
        WHERE (import_skipped_records.reason, import_skipped_records.amount)
              IS DISTINCT FROM (EXCLUDED.reason, EXCLUDED.amount)
    """
)
_ACCOUNTS = text("SELECT account_sub FROM account_projection WHERE account_sub = ANY(:subs)")

CONSTRAINT_REASONS = {
    "stripe_customers_stripe_customer_id_key": "stripe_customer_conflict",
    "subscriptions_stripe_subscription_id_key": "stripe_subscription_conflict",
    "subscriptions_plan_code_fkey": "unknown_plan",
    "subscriptions_check": "invalid_subscription_source",
    "credit_ledger_history_stripe_key_key": "stripe_key_conflict",
}


def deterministic_id(kind: str, source_id: str) -> uuid.UUID:
    """Ten sam rekord źródła daje ten sam identyfikator, więc ponowny import go nie dubluje."""
    return uuid.uuid5(IMPORT_NAMESPACE, f"{kind}:{source_id}")


def integrity_reason(error: IntegrityError) -> str:
    constraint = getattr(getattr(error.orig, "__cause__", None), "constraint_name", None)
    return CONSTRAINT_REASONS.get(str(constraint), "constraint_violation")


@dataclass
class ImportOutcome:
    route: str
    accepted: int = 0
    skipped: list[dict[str, str]] = field(default_factory=list)
    errors: list[dict[str, str]] = field(default_factory=list)

    def error(self, source_id: str, reason: str) -> None:
        self.errors.append({"source_id": source_id, "reason": reason})

    async def skip(
        self, connection: AsyncConnection, source_id: str, reason: str, amount: int | None = None
    ) -> None:
        self.skipped.append({"source_id": source_id, "reason": reason})
        await connection.execute(
            _RECORD_SKIP,
            {"route": self.route, "source_id": source_id, "reason": reason, "amount": amount},
        )

    def document(self, *, dry_run: bool) -> dict[str, Any]:
        return {
            "accepted": self.accepted,
            "skipped": self.skipped,
            "errors": self.errors,
            "dry_run": dry_run,
        }


async def existing_accounts(connection: AsyncConnection, subs: list[uuid.UUID]) -> set[uuid.UUID]:
    """Konta znane projekcji `account_projection`; pozostałe rekordy są osierocone."""
    rows = await connection.execute(_ACCOUNTS, {"subs": subs})
    return {row.account_sub for row in rows}

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
