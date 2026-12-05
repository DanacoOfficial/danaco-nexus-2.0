# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/models/voices.py
# Responsibility:   Implements voices.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Głosy lektora i zgody na klonowanie głosu."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from nexus_media.models.base import NOW, Base, primary_uuid, quoted

VOICE_KINDS = ("builtin", "clone")
LATENCY_CLASSES = ("realtime", "job")
LEGAL_BASES = ("art6_1a", "art9_2a")


class VoiceConsent(Base):
    __tablename__ = "voice_consents"
    __table_args__ = (
        CheckConstraint(f"legal_basis IN ({quoted(LEGAL_BASES)})", name="ck_consents_legal_basis"),
        Index("ix_consents_user", "user_id"),
    )

    id: Mapped[uuid.UUID] = primary_uuid()
    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    speaker_name: Mapped[str] = mapped_column(Text, nullable=False)
    speaker_is_user: Mapped[bool] = mapped_column(nullable=False)
    terms_version: Mapped[str] = mapped_column(Text, nullable=False)
    statement_accepted: Mapped[bool] = mapped_column(nullable=False)
    sample_cloud_file_id: Mapped[str] = mapped_column(Text, nullable=False)
    user_statement: Mapped[str] = mapped_column(Text, nullable=False)
    legal_basis: Mapped[str] = mapped_column(Text, nullable=False)
    granted_at: Mapped[datetime] = mapped_column(server_default=NOW, nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(nullable=True)
    samples_purged_at: Mapped[datetime | None] = mapped_column(nullable=True)
    retention_until: Mapped[datetime | None] = mapped_column(nullable=True)


class Voice(Base):
    __tablename__ = "voices"
    __table_args__ = (
        CheckConstraint(f"kind IN ({quoted(VOICE_KINDS)})", name="ck_voices_kind"),
        CheckConstraint(
            f"latency_class IN ({quoted(LATENCY_CLASSES)})", name="ck_voices_latency_class"
        ),
        CheckConstraint("(kind = 'builtin') = (owner_user_id IS NULL)", name="ck_voices_owner"),
        CheckConstraint("sample_rate > 0", name="ck_voices_sample_rate"),
    )

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    engine: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(Text, nullable=False)
    label: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    consent_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("media.voice_consents.id", name="fk_voices_consent"), nullable=True
    )
    model_ref: Mapped[str] = mapped_column(Text, nullable=False)
    sample_rate: Mapped[int] = mapped_column(Integer, nullable=False)
    latency_class: Mapped[str] = mapped_column(Text, nullable=False)
    active: Mapped[bool] = mapped_column(server_default=text("true"), nullable=False)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
