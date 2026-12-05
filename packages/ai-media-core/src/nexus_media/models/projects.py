# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/models/projects.py
# Responsibility:   Implements projects.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Projekty, wersje osi czasu i klipy."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    text,
)
from sqlalchemy.dialects import postgresql as pg
from sqlalchemy.orm import Mapped, mapped_column

from nexus_media.models.base import (
    EMPTY_OBJECT,
    NOW,
    SERVICES,
    Base,
    created_at,
    primary_uuid,
    quoted,
)

PROJECT_KINDS = SERVICES
CLIP_SOURCES = ("cloud", "library", "generated")
CLIP_MEDIA_KINDS = ("image", "video", "audio")
CLIP_STATUSES = ("ready", "probing", "missing")


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = (
        CheckConstraint(f"kind IN ({quoted(PROJECT_KINDS)})", name="ck_projects_kind"),
        CheckConstraint(
            "kind = 'audio' OR (aspect IS NOT NULL AND width > 0 AND height > 0 AND fps > 0)",
            name="ck_projects_video_format",
        ),
        CheckConstraint("timeline_version >= 1", name="ck_projects_timeline_version"),
        Index(
            "ix_projects_user_updated",
            "user_id",
            text("updated_at DESC"),
            postgresql_where=text("deleted_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = primary_uuid()
    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    org_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    aspect: Mapped[str | None] = mapped_column(Text, nullable=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fps: Mapped[int | None] = mapped_column(Integer, nullable=True)
    timeline_version: Mapped[int] = mapped_column(Integer, server_default="1", nullable=False)
    template_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    cloud_folder: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = created_at()
    updated_at: Mapped[datetime] = mapped_column(server_default=NOW, nullable=False)
    deleted_at: Mapped[datetime | None] = mapped_column(nullable=True)


class Timeline(Base):
    __tablename__ = "timelines"
    __table_args__ = (
        CheckConstraint("jsonb_typeof(doc) = 'object'", name="ck_timelines_doc_object"),
        CheckConstraint("version >= 1", name="ck_timelines_version"),
    )

    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("media.projects.id", name="fk_timelines_project", ondelete="CASCADE"),
        primary_key=True,
    )
    version: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    doc: Mapped[dict[str, Any]] = mapped_column(pg.JSONB, nullable=False)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = created_at()


class Clip(Base):
    __tablename__ = "clips"
    __table_args__ = (
        CheckConstraint(f"source IN ({quoted(CLIP_SOURCES)})", name="ck_clips_source"),
        CheckConstraint(f"media_kind IN ({quoted(CLIP_MEDIA_KINDS)})", name="ck_clips_media_kind"),
        CheckConstraint(f"status IN ({quoted(CLIP_STATUSES)})", name="ck_clips_status"),
        CheckConstraint("duration_ms IS NULL OR duration_ms >= 0", name="ck_clips_duration"),
        Index("ix_clips_project", "project_id"),
        Index("ix_clips_cloud", "user_id", "cloud_file_id"),
    )

    id: Mapped[uuid.UUID] = primary_uuid()
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("media.projects.id", name="fk_clips_project", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    cloud_file_id: Mapped[str | None] = mapped_column(Text, nullable=True)
    cloud_etag: Mapped[str | None] = mapped_column(Text, nullable=True)
    library_path: Mapped[str | None] = mapped_column(Text, nullable=True)
    media_kind: Mapped[str] = mapped_column(Text, nullable=False)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height: Mapped[int | None] = mapped_column(Integer, nullable=True)
    fps: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    has_audio: Mapped[bool] = mapped_column(server_default=text("false"), nullable=False)
    probe: Mapped[dict[str, Any]] = mapped_column(
        pg.JSONB, server_default=EMPTY_OBJECT, nullable=False
    )
    sha256: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, server_default="probing", nullable=False)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
