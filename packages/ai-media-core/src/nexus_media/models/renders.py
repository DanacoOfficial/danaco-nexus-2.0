# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-media-core/src/nexus_media/models/renders.py
# Responsibility:   Implements renders.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rendery i zadania `nexus-agent` składające się na render."""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, Numeric, Text, text
from sqlalchemy.dialects import postgresql as pg
from sqlalchemy.orm import Mapped, mapped_column

from nexus_media.models.base import (
    EMPTY_ARRAY,
    EMPTY_OBJECT,
    NOW,
    SERVICES,
    Base,
    primary_uuid,
    quoted,
)

RENDER_KINDS = ("render", "operation", "preview")
JOB_TYPES = (
    "media.render", "media.probe", "media.preview", "media.operation",
    "audio.speech", "audio.transcribe", "audio.music", "audio.composition",
)  # fmt: skip
RENDER_STATUSES = ("starting", "running", "succeeded", "failed", "cancelled")
AGENT_KINDS = ("program", "tool")
TASK_STATUSES = ("starting", "running", "completed", "failed", "cancelled")


class Render(Base):
    __tablename__ = "renders"
    __table_args__ = (
        CheckConstraint(f"kind IN ({quoted(RENDER_KINDS)})", name="ck_renders_kind"),
        CheckConstraint(f"job_type IN ({quoted(JOB_TYPES)})", name="ck_renders_job_type"),
        CheckConstraint(f"service IN ({quoted(SERVICES)})", name="ck_renders_service"),
        CheckConstraint(f"status IN ({quoted(RENDER_STATUSES)})", name="ck_renders_status"),
        CheckConstraint(
            "credits_estimated >= 0 AND credits_charged >= 0", name="ck_renders_credits"
        ),
        Index("ix_renders_user_status", "user_id", "status"),
        Index("ix_renders_project", "project_id", text("queued_at DESC")),
    )

    id: Mapped[uuid.UUID] = primary_uuid()
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("media.projects.id", name="fk_renders_project", ondelete="SET NULL"),
        nullable=True,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    org_id: Mapped[uuid.UUID | None] = mapped_column(nullable=True)
    billing_account_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    job_type: Mapped[str] = mapped_column(Text, nullable=False)
    service: Mapped[str] = mapped_column(Text, nullable=False)
    timeline_version: Mapped[int | None] = mapped_column(Integer, nullable=True)
    preset: Mapped[str] = mapped_column(Text, nullable=False)
    params: Mapped[dict[str, Any]] = mapped_column(
        pg.JSONB, server_default=EMPTY_OBJECT, nullable=False
    )
    status: Mapped[str] = mapped_column(Text, server_default="starting", nullable=False)
    progress: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    outputs: Mapped[list[Any]] = mapped_column(pg.JSONB, server_default=EMPTY_ARRAY, nullable=False)
    metrics: Mapped[dict[str, Any]] = mapped_column(
        pg.JSONB, server_default=EMPTY_OBJECT, nullable=False
    )
    credits_estimated: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    credits_charged: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    machine_seconds: Mapped[Decimal | None] = mapped_column(Numeric, nullable=True)
    error_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    queued_at: Mapped[datetime] = mapped_column(server_default=NOW, nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(nullable=True)


class RenderTask(Base):
    __tablename__ = "render_tasks"
    __table_args__ = (
        CheckConstraint(
            f"agent_kind IN ({quoted(AGENT_KINDS)})", name="ck_render_tasks_agent_kind"
        ),
        CheckConstraint(f"status IN ({quoted(TASK_STATUSES)})", name="ck_render_tasks_status"),
        CheckConstraint(
            "(agent_kind = 'program' AND program IS NOT NULL)"
            " OR (agent_kind = 'tool' AND tool IS NOT NULL)",
            name="ck_render_tasks_target",
        ),
        CheckConstraint("credits_charged >= 0", name="ck_render_tasks_credits"),
        Index("uq_render_tasks_task", "task_id", unique=True),
        Index(
            "ix_render_tasks_open",
            "status",
            postgresql_where=text("status IN ('starting', 'running')"),
        ),
    )

    render_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("media.renders.id", name="fk_render_tasks_render", ondelete="CASCADE"),
        primary_key=True,
    )
    seq: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=False)
    task_id: Mapped[uuid.UUID] = mapped_column(nullable=False)
    agent_kind: Mapped[str] = mapped_column(Text, nullable=False)
    program: Mapped[str | None] = mapped_column(Text, nullable=True)
    tool: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Text, server_default="starting", nullable=False)
    output_file_refs: Mapped[list[Any]] = mapped_column(
        pg.JSONB, server_default=EMPTY_ARRAY, nullable=False
    )
    credits_charged: Mapped[int] = mapped_column(Integer, server_default="0", nullable=False)
    error_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(server_default=NOW, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(nullable=True)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
