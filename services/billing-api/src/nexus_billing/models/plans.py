# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/billing-api/src/nexus_billing/models/plans.py
# Responsibility:   Implements plans.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Tabela `plans`: ceny i Stripe (część płatności) oraz `level`, `sort_order`, `limits` z `tiers.yaml`."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, Boolean, CheckConstraint, Integer, Numeric, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.types import DateTime

from nexus_billing.models.base import Base


class Plan(Base):
    __tablename__ = "plans"
    __table_args__ = (
        CheckConstraint("credits_per_period >= 0", name="plans_credits_per_period_check"),
        CheckConstraint("price_month_minor >= 0", name="price_month_minor"),
        CheckConstraint("price_year_minor >= 0", name="price_year_minor"),
        CheckConstraint("level IN ('free', 'standard', 'premium')", name="level"),
        CheckConstraint("jsonb_typeof(limits) = 'object'", name="limits"),
    )

    code: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str | None] = mapped_column(Text)
    credits_per_period: Mapped[int | None] = mapped_column(BigInteger)
    price_month_minor: Mapped[int | None] = mapped_column(BigInteger)
    price_year_minor: Mapped[int | None] = mapped_column(BigInteger)
    vat_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), server_default=text("23"))
    currency: Mapped[str] = mapped_column(Text, server_default=text("'PLN'"))
    stripe_price_ids: Mapped[dict[str, Any]] = mapped_column(
        JSONB, server_default=text("'{}'::jsonb")
    )
    sellable: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    level: Mapped[str] = mapped_column(Text)
    sort_order: Mapped[int] = mapped_column(Integer)
    upgrade_to: Mapped[str | None] = mapped_column(Text)
    limits: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=text("'{}'::jsonb"))
    catalog_version: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
