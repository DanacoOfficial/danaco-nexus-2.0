# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/migration_import/schemas.py
# Responsibility:   Implements schemas.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Treść wsadów importu (kontrakt `billing.md`, rozdział „Migracja subskrypcji Stripe — kontrakt
danych dla poza planem 2.0”)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from nexus_billing.migration_import.outcome import MAX_BATCH


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Batch[ItemT: Record](BaseModel):
    """Wsad do 500 rekordów; `dry_run` wykonuje całą logikę i cofa zapis."""

    model_config = ConfigDict(extra="forbid")
    dry_run: bool = False
    items: list[ItemT] = Field(max_length=MAX_BATCH)


class SubscriptionRecord(Record):
    account_sub: uuid.UUID
    source: Literal["stripe", "operator"]
    plan_code: str = Field(min_length=1)
    status: Literal["none", "active", "past_due", "canceled", "incomplete"]
    period: Literal["month", "year"] | None = None
    current_period_start: datetime | None = None
    current_period_end: datetime | None = None
    cancel_at_period_end: bool = False
    coupon_code: str | None = None
    stripe_customer_id: str | None = None
    stripe_subscription_id: str | None = None
    legacy_reference: str | None = None
    last_event_at: datetime | None = None


class OpeningBalanceRecord(Record):
    billing_account_sub: uuid.UUID
    balance: int = Field(ge=0)
    granted: int = Field(ge=0)
    used: int = Field(ge=0)
    source_balance_after_last: int


class LedgerHistoryRecord(Record):
    source_id: str = Field(min_length=1)
    billing_account_sub: uuid.UUID
    delta: int
    balance_after: int
    reason: str = Field(min_length=1)
    description: str = ""
    run_id: str | None = None
    stripe_key: str | None = None
    created_at: datetime


class StripeEventRecord(Record):
    id: str = Field(pattern=r"^evt_")
    type: str = Field(min_length=1)
    status: Literal["received", "processing", "processed", "skipped", "failed", "abandoned"]
    received_at: datetime
    processed_at: datetime | None = None
    livemode: bool = False


class FunnelTestAccount(Record):
    account_sub: uuid.UUID
    reason: str = Field(default="", max_length=40)
    marked_at: datetime


class FunnelEntrySource(Record):
    account_sub: uuid.UUID
    utm_source: str = Field(default="", max_length=100)
    utm_medium: str = Field(default="", max_length=100)
    utm_campaign: str = Field(default="", max_length=100)
    utm_content: str = Field(default="", max_length=100)
    utm_term: str = Field(default="", max_length=100)
    entry_page: str = Field(default="", max_length=200)
    referrer_domain: str = Field(default="", max_length=253)
    cta: str = Field(default="", max_length=60)
    saved_at: datetime


class FunnelEvent(Record):
    source_id: str = Field(min_length=1)
    account_sub: uuid.UUID
    type: str = Field(min_length=1, max_length=80)
    time: datetime
    plan: str | None = Field(default=None, max_length=10)
    tier: str | None = Field(default=None, max_length=40)
    amount_minor: int | None = None
    currency: str | None = Field(default=None, min_length=3, max_length=3)


class MarginParameter(Record):
    name: str = Field(min_length=1, max_length=40)
    value: str = Field(min_length=1, max_length=40)
    changed_at: datetime


class FunnelBatch(Record):
    """Klasa przechowuje wsad lejka: cztery listy, razem do 500 rekordów."""

    dry_run: bool = False
    test_accounts: list[FunnelTestAccount] = Field(default_factory=list, max_length=MAX_BATCH)
    entry_sources: list[FunnelEntrySource] = Field(default_factory=list, max_length=MAX_BATCH)
    events: list[FunnelEvent] = Field(default_factory=list, max_length=MAX_BATCH)
    margin_parameters: list[MarginParameter] = Field(default_factory=list, max_length=MAX_BATCH)

    def size(self) -> int:
        return (
            len(self.test_accounts)
            + len(self.entry_sources)
            + len(self.events)
            + len(self.margin_parameters)
        )


class StripeMetadataRequest(Record):
    dry_run: bool = True
    accounts: list[uuid.UUID] = Field(max_length=MAX_BATCH)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
