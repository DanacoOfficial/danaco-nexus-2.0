# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/entitlements/models.py
# Responsibility:   Implements models.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Modele tabel uprawnień (billing.md, rozdział „Model danych (wspólny z `platnosci`, baza `nexus_billing`)”); schemat: migracja 0005."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PgUuid
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import DateTime

from nexus_billing.models.base import Base

NOW = text("now()")
EMPTY_OBJECT = text("'{}'::jsonb")


class EntitlementFeature(Base):
    __tablename__ = "entitlement_features"
    __table_args__ = (
        CheckConstraint("kind IN ('access', 'quota', 'rate', 'metered')", name="kind"),
    )

    key: Mapped[str] = mapped_column(Text, primary_key=True)
    service: Mapped[str] = mapped_column(Text)
    kind: Mapped[str] = mapped_column(Text)
    unit: Mapped[str | None] = mapped_column(Text)
    premium_only: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    description: Mapped[str] = mapped_column(Text, server_default=text("''"))


class AccountProjection(Base):
    __tablename__ = "account_projection"
    __table_args__ = (CheckConstraint("kind IN ('regular', 'trial', 'operator')", name="kind"),)

    account_sub: Mapped[UUID] = mapped_column(PgUuid(as_uuid=True), primary_key=True)
    kind: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(Text)
    email_verified: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)
    deletion_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    source_event_id: Mapped[UUID | None] = mapped_column(PgUuid(as_uuid=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)


class SubjectEntitlement(Base):
    __tablename__ = "subject_entitlements"
    __table_args__ = (
        CheckConstraint("plan IN ('free', 'standard', 'premium')", name="plan"),
        CheckConstraint(
            "state IN ('trial_account', 'unverified', 'free', 'plan_active',"
            " 'plan_canceling', 'plan_grace', 'disabled')",
            name="state",
        ),
        CheckConstraint("paid_state IN ('none', 'active', 'grace')", name="paid_state"),
        CheckConstraint("source IN ('own', 'override')", name="source"),
        CheckConstraint("jsonb_typeof(limits) = 'object'", name="limits"),
        CheckConstraint("plan <> 'premium' OR active", name="premium_requires_active"),
        Index("subject_entitlements_org", "org_id", postgresql_where=text("org_id IS NOT NULL")),
    )

    sub: Mapped[UUID] = mapped_column(PgUuid(as_uuid=True), primary_key=True)
    plan: Mapped[str] = mapped_column(Text)
    active: Mapped[bool] = mapped_column(Boolean)
    tier_code: Mapped[str] = mapped_column(Text, ForeignKey("plans.code"))
    org_id: Mapped[UUID | None] = mapped_column(PgUuid(as_uuid=True))
    state: Mapped[str] = mapped_column(Text)
    paid_state: Mapped[str] = mapped_column(Text, server_default=text("'none'"))
    source: Mapped[str] = mapped_column(Text, server_default=text("'own'"))
    version: Mapped[int] = mapped_column(BigInteger, server_default=text("1"))
    limits: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=EMPTY_OBJECT)
    computed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)


class EntitlementOverride(Base):
    __tablename__ = "entitlement_overrides"

    sub: Mapped[UUID] = mapped_column(PgUuid(as_uuid=True), primary_key=True)
    feature_key: Mapped[str] = mapped_column(
        Text, ForeignKey("entitlement_features.key"), primary_key=True
    )
    value: Mapped[Any] = mapped_column(JSONB)
    reason: Mapped[str] = mapped_column(Text)
    set_by: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)


class LimitReservation(Base):
    __tablename__ = "limit_reservations"
    __table_args__ = (
        CheckConstraint("amount > 0", name="amount"),
        CheckConstraint("state IN ('held', 'committed', 'released', 'expired')", name="state"),
        UniqueConstraint("sub", "idempotency_key"),
        Index(
            "limit_reservations_active",
            "sub",
            "metric",
            postgresql_where=text("state IN ('held', 'committed')"),
        ),
        Index(
            "limit_reservations_expiry",
            "expires_at",
            postgresql_where=text("state = 'held'"),
        ),
    )

    id: Mapped[UUID] = mapped_column(PgUuid(as_uuid=True), primary_key=True)
    sub: Mapped[UUID] = mapped_column(PgUuid(as_uuid=True))
    metric: Mapped[str] = mapped_column(Text)
    amount: Mapped[Decimal] = mapped_column(Numeric)
    state: Mapped[str] = mapped_column(Text)
    idempotency_key: Mapped[UUID] = mapped_column(PgUuid(as_uuid=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)


class UsageCounter(Base):
    __tablename__ = "usage_counters"

    sub: Mapped[UUID] = mapped_column(PgUuid(as_uuid=True), primary_key=True)
    metric: Mapped[str] = mapped_column(Text, primary_key=True)
    component: Mapped[str] = mapped_column(Text, primary_key=True, server_default=text("''"))
    period_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    org_id: Mapped[UUID | None] = mapped_column(PgUuid(as_uuid=True))
    value: Mapped[Decimal] = mapped_column(Numeric, server_default=text("0"))
    period_end: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    measured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    source_service: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=NOW)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
