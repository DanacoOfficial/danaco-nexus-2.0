# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/models/transcripts.py
# Responsibility:   Implements transcripts.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Transkrypcje nagrań i ich segmenty."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Numeric, Text, text
from sqlalchemy.dialects import postgresql as pg
from sqlalchemy.orm import Mapped, mapped_column

from nexus_media.models.base import EMPTY_ARRAY, NOW, Base, primary_uuid, quoted

TRANSCRIPT_SOURCES = ("cloud", "render", "sync")
TRANSCRIPT_ENGINES = ("faster-whisper", "whisperx")


class Transcript(Base):
    __tablename__ = "transcripts"
    __table_args__ = (
        CheckConstraint(f"source IN ({quoted(TRANSCRIPT_SOURCES)})", name="ck_transcripts_source"),
        CheckConstraint(f"engine IN ({quoted(TRANSCRIPT_ENGINES)})", name="ck_transcripts_engine"),
        CheckConstraint("duration_ms IS NULL OR duration_ms >= 0", name="ck_transcripts_duration"),
        Index("ix_transcripts_user_created", "user_id", text("created_at DESC")),
    )

    id: Mapped[uuid.UUID] = primary_uuid()
    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    org_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    source_cloud_file_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    render_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("media.renders.id", name="fk_transcripts_render", ondelete="SET NULL"),
        nullable=True,
    )
    language: Mapped[str | None] = mapped_column(Text, nullable=True)
    language_probability: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    engine: Mapped[str] = mapped_column(Text, nullable=False)
    model: Mapped[str] = mapped_column(Text, nullable=False)
    diarized: Mapped[bool] = mapped_column(server_default=text("false"), nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    outputs: Mapped[list[Any]] = mapped_column(pg.JSONB, server_default=EMPTY_ARRAY, nullable=False)
    run_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(server_default=NOW, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(nullable=True)


class TranscriptSegment(Base):
    __tablename__ = "transcript_segments"
    __table_args__ = (
        CheckConstraint("end_ms >= start_ms", name="ck_segments_range"),
        CheckConstraint("start_ms >= 0", name="ck_segments_start"),
    )

    transcript_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("media.transcripts.id", name="fk_segments_transcript", ondelete="CASCADE"),
        primary_key=True,
    )
    idx: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    start_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    end_ms: Mapped[int] = mapped_column(Integer, nullable=False)
    speaker: Mapped[str | None] = mapped_column(Text, nullable=True)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    words: Mapped[list[Any] | None] = mapped_column(pg.JSONB, nullable=True)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
