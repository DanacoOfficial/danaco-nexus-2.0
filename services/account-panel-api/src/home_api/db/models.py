# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/src/home_api/db/models.py
# Responsibility:   Implements models.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Index,
    Integer,
    LargeBinary,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from home_api.db.base import Base

EMPTY_OBJECT = text("'{}'::jsonb")
EMPTY_ARRAY = text("'[]'::jsonb")
NOW = func.now()


def timestamp(*, nullable: bool = False, default_now: bool = True) -> Mapped[datetime]:
    return mapped_column(
        DateTime(timezone=True),
        nullable=nullable,
        server_default=NOW if default_now and not nullable else None,
    )


class AccountProfile(Base):
    __tablename__ = "account_profile"

    sub: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    company: Mapped[str | None] = mapped_column(String(200))
    avatar_object_key: Mapped[str | None] = mapped_column(Text)
    avatar_hash: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = timestamp()
    updated_at: Mapped[datetime] = timestamp()


class SharedPreferences(Base):
    __tablename__ = "shared_preferences"
    __table_args__ = (
        CheckConstraint("theme IN ('system', 'light', 'dark')", name="theme"),
        CheckConstraint("language IN ('pl', 'en')", name="language"),
        CheckConstraint("week_start IN (1, 6, 7)", name="week_start"),
        CheckConstraint(
            "date_format IN ('dd.mm.rrrr', 'rrrr-mm-dd', 'mm/dd/rrrr')", name="date_format"
        ),
    )

    sub: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    theme: Mapped[str] = mapped_column(String(8), server_default="system")
    reduced_motion: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    language: Mapped[str] = mapped_column(String(5), server_default="pl")
    time_zone: Mapped[str] = mapped_column(String(64), server_default="Europe/Warsaw")
    start_app: Mapped[str] = mapped_column(String(32), server_default="home")
    date_format: Mapped[str] = mapped_column(String(16), server_default="dd.mm.rrrr")
    week_start: Mapped[int] = mapped_column(SmallInteger, server_default=text("1"))
    single_key_shortcuts: Mapped[bool] = mapped_column(Boolean, server_default=text("true"))
    notifications: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=EMPTY_OBJECT)
    version: Mapped[int] = mapped_column(BigInteger, server_default=text("1"))
    updated_at: Mapped[datetime] = timestamp()
    updated_by: Mapped[str] = mapped_column(String(32))


class AppSettings(Base):
    __tablename__ = "app_settings"
    __table_args__ = (
        CheckConstraint("octet_length(settings::text) <= 16384", name="settings_size"),
    )

    sub: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    app_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    schema_version: Mapped[int] = mapped_column(Integer)
    settings: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=EMPTY_OBJECT)
    version: Mapped[int] = mapped_column(BigInteger, server_default=text("1"))
    updated_at: Mapped[datetime] = timestamp()


class AppSettingsSchema(Base):
    __tablename__ = "app_settings_schema"
    __table_args__ = (
        Index("ix_app_settings_schema_latest", "app_id", text("schema_version DESC")),
    )

    app_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    schema_version: Mapped[int] = mapped_column(Integer, primary_key=True)
    json_schema: Mapped[dict[str, Any]] = mapped_column(JSONB)
    registered_at: Mapped[datetime] = timestamp()
    component_version: Mapped[str] = mapped_column(String(40))


class AppTileLayout(Base):
    __tablename__ = "app_tile_layout"
    __table_args__ = (UniqueConstraint("sub", "position", deferrable=True, initially="DEFERRED"),)

    sub: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    app_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    position: Mapped[int] = mapped_column(SmallInteger)
    pinned: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    hidden: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))
    updated_at: Mapped[datetime] = timestamp()


class AppMaintenance(Base):
    __tablename__ = "app_maintenance"

    app_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean)
    message: Mapped[str | None] = mapped_column(String(300))
    until: Mapped[datetime | None] = timestamp(nullable=True)
    set_by: Mapped[str] = mapped_column(String(64))
    updated_at: Mapped[datetime] = timestamp()


class OnboardingState(Base):
    __tablename__ = "onboarding_state"
    __table_args__ = (
        CheckConstraint("stage IN ('new', 'in_progress', 'completed', 'dismissed')", name="stage"),
    )

    sub: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    stage: Mapped[str] = mapped_column(String(16))
    created_at: Mapped[datetime] = timestamp()
    updated_at: Mapped[datetime] = timestamp()


class OnboardingStep(Base):
    __tablename__ = "onboarding_step"

    sub: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    step_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    completed_at: Mapped[datetime] = timestamp()


class AccountNotice(Base):
    __tablename__ = "account_notice"
    __table_args__ = (
        CheckConstraint(
            "kind IN ('credentials_changed', 'payment_failed', 'credits_low', "
            "'credits_exhausted', 'usage_threshold', 'export_ready', 'migrated')",
            name="kind",
        ),
        Index("ix_account_notice_sub_active", "sub", postgresql_where=text("dismissed_at IS NULL")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    sub: Mapped[uuid.UUID] = mapped_column(Uuid)
    kind: Mapped[str] = mapped_column(String(32))
    data: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=EMPTY_OBJECT)
    source_event_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, unique=True)
    created_at: Mapped[datetime] = timestamp()
    dismissed_at: Mapped[datetime | None] = timestamp(nullable=True)
    expires_at: Mapped[datetime | None] = timestamp(nullable=True)


class ExportPart(Base):
    __tablename__ = "export_part"
    __table_args__ = (
        CheckConstraint("status IN ('queued', 'building', 'delivered', 'failed')", name="status"),
        Index(
            "ix_export_part_pending",
            "status",
            postgresql_where=text("status IN ('queued', 'failed')"),
        ),
    )

    export_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    sub: Mapped[uuid.UUID] = mapped_column(Uuid)
    status: Mapped[str] = mapped_column(String(12))
    attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = timestamp()
    delivered_at: Mapped[datetime | None] = timestamp(nullable=True)


class ShareItem(Base):
    __tablename__ = "share_item"
    __table_args__ = (Index("ix_share_item_expires_at", "expires_at"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    sub: Mapped[uuid.UUID] = mapped_column(Uuid)
    title: Mapped[str | None] = mapped_column(String(300))
    text: Mapped[str | None] = mapped_column(Text)
    url: Mapped[str | None] = mapped_column(Text)
    files: Mapped[list[dict[str, Any]]] = mapped_column(JSONB, server_default=EMPTY_ARRAY)
    created_at: Mapped[datetime] = timestamp()
    expires_at: Mapped[datetime] = timestamp(default_now=False)


class IdempotencyRecord(Base):
    __tablename__ = "idempotency_record"

    sub: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    route: Mapped[str] = mapped_column(String(200), primary_key=True)
    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    request_hash: Mapped[bytes] = mapped_column(LargeBinary)
    response_status: Mapped[int | None] = mapped_column(SmallInteger)
    response_body: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = timestamp()


class EventOutbox(Base):
    __tablename__ = "event_outbox"
    __table_args__ = (
        Index(
            "ix_event_outbox_unpublished",
            "created_at",
            postgresql_where=text("published_at IS NULL"),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    stream: Mapped[str] = mapped_column(String(64))
    envelope: Mapped[dict[str, Any]] = mapped_column(JSONB)
    attempts: Mapped[int] = mapped_column(Integer, server_default=text("0"))
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = timestamp()
    published_at: Mapped[datetime | None] = timestamp(nullable=True)


class ProcessedEvent(Base):
    __tablename__ = "processed_events"

    group_name: Mapped[str] = mapped_column(String(64), primary_key=True)
    event_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    processed_at: Mapped[datetime] = timestamp()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
