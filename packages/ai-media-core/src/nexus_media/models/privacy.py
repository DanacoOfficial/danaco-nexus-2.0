# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/models/privacy.py
# Responsibility:   Implements privacy.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Idempotencja procedur prywatności oraz dziennik audytu z łańcuchem skrótów."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, Index, LargeBinary, Text, UniqueConstraint, text
from sqlalchemy.dialects import postgresql as pg
from sqlalchemy.orm import Mapped, mapped_column

from nexus_media.models.base import EMPTY_OBJECT, NOW, SERVICES, Base, quoted

PRIVACY_KINDS = ("deletion", "export")
AUDIT_OUTCOMES = ("success", "denied", "failed")
AUDIT_ACTOR_TYPES = ("user", "agent_run", "operator", "system")


class PrivacyRequest(Base):
    __tablename__ = "privacy_requests"
    __table_args__ = (
        CheckConstraint(f"service IN ({quoted(SERVICES)})", name="ck_privacy_service"),
        CheckConstraint(f"kind IN ({quoted(PRIVACY_KINDS)})", name="ck_privacy_kind"),
        UniqueConstraint("id", "service", name="uq_privacy_requests_id_service"),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    service: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    counts: Mapped[dict[str, Any]] = mapped_column(
        pg.JSONB, server_default=EMPTY_OBJECT, nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(server_default=NOW, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_log"
    __table_args__ = (
        CheckConstraint(f"component IN ({quoted(SERVICES)})", name="ck_audit_component"),
        CheckConstraint(f"outcome IN ({quoted(AUDIT_OUTCOMES)})", name="ck_audit_outcome"),
        CheckConstraint(f"actor_type IN ({quoted(AUDIT_ACTOR_TYPES)})", name="ck_audit_actor_type"),
        Index("ix_audit_subject", "subject_sub", text("time DESC")),
        Index("ix_audit_action", "action", "time"),
        Index("ix_audit_pending", "time", postgresql_where=text("forwarded_at IS NULL")),
    )

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    time: Mapped[datetime] = mapped_column(nullable=False)
    component: Mapped[str] = mapped_column(Text, nullable=False)
    action: Mapped[str] = mapped_column(Text, nullable=False)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    actor_type: Mapped[str] = mapped_column(Text, nullable=False)
    actor_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    subject_sub: Mapped[str | None] = mapped_column(Text, nullable=True)
    org_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    run_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    request_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    target_type: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    details: Mapped[dict[str, Any]] = mapped_column(
        pg.JSONB, server_default=EMPTY_OBJECT, nullable=False
    )
    ip_prefix: Mapped[str | None] = mapped_column(pg.CIDR, nullable=True)
    auth_context: Mapped[dict[str, Any] | None] = mapped_column(pg.JSONB, nullable=True)
    prev_hash: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    entry_hash: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    forwarded_at: Mapped[datetime | None] = mapped_column(nullable=True)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
