# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/models/usage.py
# Responsibility:   Implements usage.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zużycie tras synchronicznych audio do raportowania w rozliczeniach."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects import postgresql as pg
from sqlalchemy.orm import Mapped, mapped_column

from nexus_media.models.base import NOW, Base, quoted

USAGE_ROUTES = ("speech", "transcriptions")


class UsageOutbox(Base):
    __tablename__ = "usage_outbox"
    __table_args__ = (
        CheckConstraint("service = 'audio'", name="ck_usage_service"),
        CheckConstraint(f"route IN ({quoted(USAGE_ROUTES)})", name="ck_usage_route"),
        UniqueConstraint("idempotency_key", name="uq_usage_key"),
        Index("ix_usage_pending", "reported_at", postgresql_where=text("reported_at IS NULL")),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    idempotency_key: Mapped[str] = mapped_column(Text, nullable=False)
    reservation_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    billing_account_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    service: Mapped[str] = mapped_column(Text, nullable=False)
    route: Mapped[str] = mapped_column(Text, nullable=False)
    units: Mapped[dict[str, Any]] = mapped_column(pg.JSONB, nullable=False)
    run_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    conversation_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(server_default=NOW, nullable=False)
    reported_at: Mapped[datetime | None] = mapped_column(nullable=True)
    attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"), nullable=False)
    billing_usage_id: Mapped[str | None] = mapped_column(Text, nullable=True)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
