# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/account-panel-api/src/home_api/notifications/models.py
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
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from home_api.db.base import Base
from home_api.db.models import EMPTY_OBJECT, timestamp

SCHEMA = "notifications"


def one_of(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(value) for value in values)})"


DEVICE_CHANNELS = ("webpush", "fcm", "apns", "sse_one")
APNS_ENVIRONMENTS = ("production", "sandbox")
PREVIEW_MODES = ("none", "sender", "content")
EMAIL_DIGESTS = ("off", "daily")
PRIORITIES = ("low", "normal", "high", "urgent")
DELIVERY_CHANNELS = ("inapp", "webpush", "fcm", "apns", "email")
DELIVERY_KINDS = ("show", "close")
DELIVERY_STATES = ("queued", "held", "sending", "sent", "failed", "dropped")


class NotificationDevice(Base):
    __tablename__ = "notification_devices"
    __table_args__ = (
        UniqueConstraint("endpoint_hash"),
        CheckConstraint(one_of("channel", DEVICE_CHANNELS), name="channel"),
        CheckConstraint(
            "apns_environment IS NULL OR " + one_of("apns_environment", APNS_ENVIRONMENTS),
            name="apns_environment",
        ),
        Index(
            "ix_notification_devices_sub_active",
            "sub",
            postgresql_where=text("disabled_at IS NULL"),
        ),
        Index(
            "ix_notification_devices_disabled_at",
            "disabled_at",
            postgresql_where=text("disabled_at IS NOT NULL"),
        ),
        {"schema": SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    sub: Mapped[uuid.UUID] = mapped_column(Uuid)
    channel: Mapped[str] = mapped_column(String(16))
    endpoint_hash: Mapped[str] = mapped_column(String(64))
    endpoint_enc: Mapped[bytes] = mapped_column(LargeBinary)
    p256dh: Mapped[str | None] = mapped_column(Text)
    auth: Mapped[str | None] = mapped_column(Text)
    client_id: Mapped[str] = mapped_column(String(64))
    apns_topic: Mapped[str | None] = mapped_column(String(200))
    apns_environment: Mapped[str | None] = mapped_column(String(10))
    label: Mapped[str | None] = mapped_column(String(100))
    user_agent: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = timestamp()
    last_seen_at: Mapped[datetime | None] = timestamp(nullable=True)
    last_success_at: Mapped[datetime | None] = timestamp(nullable=True)
    failures: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    disabled_at: Mapped[datetime | None] = timestamp(nullable=True)
    disabled_reason: Mapped[str | None] = mapped_column(String(64))


class NotificationSettings(Base):
    __tablename__ = "notification_settings"
    __table_args__ = (
        CheckConstraint(one_of("preview_mode", PREVIEW_MODES), name="preview_mode"),
        CheckConstraint(one_of("email_digest", EMAIL_DIGESTS), name="email_digest"),
        {"schema": SCHEMA},
    )

    sub: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    preview_mode: Mapped[str] = mapped_column(String(8), server_default="sender")
    email_digest: Mapped[str] = mapped_column(String(8), server_default="off")
    paused_until: Mapped[datetime | None] = timestamp(nullable=True)
    version: Mapped[int] = mapped_column(BigInteger, server_default=text("1"))
    updated_at: Mapped[datetime] = timestamp()


class NotificationChannelPreference(Base):
    __tablename__ = "notification_channel_preferences"
    __table_args__ = (
        CheckConstraint(one_of("channel", DELIVERY_CHANNELS), name="channel"),
        {"schema": SCHEMA},
    )

    sub: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    app: Mapped[str] = mapped_column(String(32), primary_key=True)
    kind: Mapped[str] = mapped_column(String(64), primary_key=True)
    channel: Mapped[str] = mapped_column(String(16), primary_key=True)
    enabled: Mapped[bool] = mapped_column(Boolean)
    updated_at: Mapped[datetime] = timestamp()


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        UniqueConstraint("sub", "dedupe_key"),
        CheckConstraint(one_of("priority", PRIORITIES), name="priority"),
        CheckConstraint("count >= 1", name="count"),
        Index("ix_notifications_sub_created_at", "sub", text("created_at DESC")),
        Index(
            "ix_notifications_sub_unread",
            "sub",
            postgresql_where=text("read_at IS NULL AND archived_at IS NULL"),
        ),
        Index(
            "ix_notifications_sub_group_key_unread",
            "sub",
            "group_key",
            postgresql_where=text("read_at IS NULL"),
        ),
        Index("ix_notifications_read_at", "read_at", postgresql_where=text("read_at IS NOT NULL")),
        {"schema": SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    sub: Mapped[uuid.UUID] = mapped_column(Uuid)
    app: Mapped[str] = mapped_column(String(32))
    kind: Mapped[str] = mapped_column(String(64))
    priority: Mapped[str] = mapped_column(String(8), server_default="normal")
    event_id: Mapped[uuid.UUID] = mapped_column(Uuid)
    dedupe_key: Mapped[str] = mapped_column(String(200))
    group_key: Mapped[str | None] = mapped_column(String(200))
    count: Mapped[int] = mapped_column(Integer, server_default=text("1"))
    title: Mapped[str] = mapped_column(String(120))
    body: Mapped[str | None] = mapped_column(String(120))
    actor_name: Mapped[str | None] = mapped_column(String(80))
    url: Mapped[str] = mapped_column(String(512))
    object_id: Mapped[str | None] = mapped_column(String(256))
    created_at: Mapped[datetime] = timestamp()
    updated_at: Mapped[datetime] = timestamp()
    seen_at: Mapped[datetime | None] = timestamp(nullable=True)
    read_at: Mapped[datetime | None] = timestamp(nullable=True)
    archived_at: Mapped[datetime | None] = timestamp(nullable=True)
    expires_at: Mapped[datetime | None] = timestamp(nullable=True)


class NotificationDelivery(Base):
    __tablename__ = "notification_deliveries"
    __table_args__ = (
        CheckConstraint(one_of("channel", DELIVERY_CHANNELS), name="channel"),
        CheckConstraint(one_of("kind_of_delivery", DELIVERY_KINDS), name="kind_of_delivery"),
        CheckConstraint(one_of("state", DELIVERY_STATES), name="state"),
        Index("ix_notification_deliveries_state_next_attempt_at", "state", "next_attempt_at"),
        Index("ix_notification_deliveries_notification_id", "notification_id"),
        Index("ix_notification_deliveries_created_at", "created_at"),
        {"schema": SCHEMA},
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    notification_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(f"{SCHEMA}.notifications.id", ondelete="CASCADE")
    )
    device_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey(f"{SCHEMA}.notification_devices.id", ondelete="SET NULL")
    )
    channel: Mapped[str] = mapped_column(String(8))
    kind_of_delivery: Mapped[str] = mapped_column(String(8), server_default="show")
    state: Mapped[str] = mapped_column(String(8), server_default="queued")
    attempts: Mapped[int] = mapped_column(SmallInteger, server_default=text("0"))
    next_attempt_at: Mapped[datetime | None] = timestamp(nullable=True)
    last_status: Mapped[int | None] = mapped_column(Integer)
    last_error: Mapped[str | None] = mapped_column(String(200))
    created_at: Mapped[datetime] = timestamp()
    sent_at: Mapped[datetime | None] = timestamp(nullable=True)


class NotificationEmailQueue(Base):
    __tablename__ = "notification_email_queue"
    __table_args__ = ({"schema": SCHEMA},)

    delivery_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey(f"{SCHEMA}.notification_deliveries.id", ondelete="CASCADE"),
        primary_key=True,
    )
    to_address: Mapped[str] = mapped_column(String(320))
    template: Mapped[str] = mapped_column(String(64))
    variables: Mapped[dict[str, Any]] = mapped_column(JSONB, server_default=EMPTY_OBJECT)
    message_id: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = timestamp()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
