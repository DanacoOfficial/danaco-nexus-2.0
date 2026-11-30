# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Schemat notifications: urządzenia, preferencje, powiadomienia, dostawy i kolejka e-mail

Faza: expand
Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence
from datetime import datetime

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

SCHEMA = "notifications"


def timestamp(name: str, *, default_now: bool = False) -> sa.Column[datetime]:
    return sa.Column(
        name,
        sa.DateTime(timezone=True),
        server_default=sa.text("now()") if default_now else None,
        nullable=not default_now,
    )


def upgrade() -> None:
    op.execute(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}")
    op.create_table(
        "notification_devices",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("channel", sa.String(length=16), nullable=False),
        sa.Column("endpoint_hash", sa.String(length=64), nullable=False),
        sa.Column("endpoint_enc", sa.LargeBinary(), nullable=False),
        sa.Column("p256dh", sa.Text(), nullable=True),
        sa.Column("auth", sa.Text(), nullable=True),
        sa.Column("client_id", sa.String(length=64), nullable=False),
        sa.Column("apns_topic", sa.String(length=200), nullable=True),
        sa.Column("apns_environment", sa.String(length=10), nullable=True),
        sa.Column("label", sa.String(length=100), nullable=True),
        sa.Column("user_agent", sa.String(length=300), nullable=True),
        timestamp("created_at", default_now=True),
        timestamp("last_seen_at"),
        timestamp("last_success_at"),
        sa.Column("failures", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
        timestamp("disabled_at"),
        sa.Column("disabled_reason", sa.String(length=64), nullable=True),
        sa.CheckConstraint(
            "channel IN ('webpush', 'fcm', 'apns', 'sse_one')",
            name=op.f("ck_notification_devices_channel"),
        ),
        sa.CheckConstraint(
            "apns_environment IS NULL OR apns_environment IN ('production', 'sandbox')",
            name=op.f("ck_notification_devices_apns_environment"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notification_devices")),
        sa.UniqueConstraint("endpoint_hash", name=op.f("uq_notification_devices_endpoint_hash")),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_notification_devices_sub_active",
        "notification_devices",
        ["sub"],
        schema=SCHEMA,
        postgresql_where=sa.text("disabled_at IS NULL"),
    )
    op.create_index(
        "ix_notification_devices_disabled_at",
        "notification_devices",
        ["disabled_at"],
        schema=SCHEMA,
        postgresql_where=sa.text("disabled_at IS NOT NULL"),
    )
    op.create_table(
        "notification_settings",
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("preview_mode", sa.String(length=8), server_default="sender", nullable=False),
        sa.Column("email_digest", sa.String(length=8), server_default="off", nullable=False),
        timestamp("paused_until"),
        sa.Column("version", sa.BigInteger(), server_default=sa.text("1"), nullable=False),
        timestamp("updated_at", default_now=True),
        sa.CheckConstraint(
            "preview_mode IN ('none', 'sender', 'content')",
            name=op.f("ck_notification_settings_preview_mode"),
        ),
        sa.CheckConstraint(
            "email_digest IN ('off', 'daily')", name=op.f("ck_notification_settings_email_digest")
        ),
        sa.PrimaryKeyConstraint("sub", name=op.f("pk_notification_settings")),
        schema=SCHEMA,
    )
    op.create_table(
        "notification_channel_preferences",
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("app", sa.String(length=32), nullable=False),
        sa.Column("kind", sa.String(length=64), nullable=False),
        sa.Column("channel", sa.String(length=16), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        timestamp("updated_at", default_now=True),
        sa.CheckConstraint(
            "channel IN ('inapp', 'webpush', 'fcm', 'apns', 'email')",
            name=op.f("ck_notification_channel_preferences_channel"),
        ),
        sa.PrimaryKeyConstraint(
            "sub", "app", "kind", "channel", name=op.f("pk_notification_channel_preferences")
        ),
        schema=SCHEMA,
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("app", sa.String(length=32), nullable=False),
        sa.Column("kind", sa.String(length=64), nullable=False),
        sa.Column("priority", sa.String(length=8), server_default="normal", nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("dedupe_key", sa.String(length=200), nullable=False),
        sa.Column("group_key", sa.String(length=200), nullable=True),
        sa.Column("count", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("body", sa.String(length=120), nullable=True),
        sa.Column("actor_name", sa.String(length=80), nullable=True),
        sa.Column("url", sa.String(length=512), nullable=False),
        sa.Column("object_id", sa.String(length=256), nullable=True),
        timestamp("created_at", default_now=True),
        timestamp("updated_at", default_now=True),
        timestamp("seen_at"),
        timestamp("read_at"),
        timestamp("archived_at"),
        timestamp("expires_at"),
        sa.CheckConstraint(
            "priority IN ('low', 'normal', 'high', 'urgent')",
            name=op.f("ck_notifications_priority"),
        ),
        sa.CheckConstraint("count >= 1", name=op.f("ck_notifications_count")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notifications")),
        sa.UniqueConstraint("sub", "dedupe_key", name=op.f("uq_notifications_sub_dedupe_key")),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_notifications_sub_created_at",
        "notifications",
        ["sub", sa.text("created_at DESC")],
        schema=SCHEMA,
    )
    op.create_index(
        "ix_notifications_sub_unread",
        "notifications",
        ["sub"],
        schema=SCHEMA,
        postgresql_where=sa.text("read_at IS NULL AND archived_at IS NULL"),
    )
    op.create_index(
        "ix_notifications_sub_group_key_unread",
        "notifications",
        ["sub", "group_key"],
        schema=SCHEMA,
        postgresql_where=sa.text("read_at IS NULL"),
    )
    op.create_index(
        "ix_notifications_read_at",
        "notifications",
        ["read_at"],
        schema=SCHEMA,
        postgresql_where=sa.text("read_at IS NOT NULL"),
    )
    op.create_table(
        "notification_deliveries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("notification_id", sa.Uuid(), nullable=False),
        sa.Column("device_id", sa.Uuid(), nullable=True),
        sa.Column("channel", sa.String(length=8), nullable=False),
        sa.Column("kind_of_delivery", sa.String(length=8), server_default="show", nullable=False),
        sa.Column("state", sa.String(length=8), server_default="queued", nullable=False),
        sa.Column("attempts", sa.SmallInteger(), server_default=sa.text("0"), nullable=False),
        timestamp("next_attempt_at"),
        sa.Column("last_status", sa.Integer(), nullable=True),
        sa.Column("last_error", sa.String(length=200), nullable=True),
        timestamp("created_at", default_now=True),
        timestamp("sent_at"),
        sa.CheckConstraint(
            "channel IN ('inapp', 'webpush', 'fcm', 'apns', 'email')",
            name=op.f("ck_notification_deliveries_channel"),
        ),
        sa.CheckConstraint(
            "kind_of_delivery IN ('show', 'close')",
            name=op.f("ck_notification_deliveries_kind_of_delivery"),
        ),
        sa.CheckConstraint(
            "state IN ('queued', 'held', 'sending', 'sent', 'failed', 'dropped')",
            name=op.f("ck_notification_deliveries_state"),
        ),
        sa.ForeignKeyConstraint(
            ["notification_id"],
            [f"{SCHEMA}.notifications.id"],
            name=op.f("fk_notification_deliveries_notification_id_notifications"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["device_id"],
            [f"{SCHEMA}.notification_devices.id"],
            name=op.f("fk_notification_deliveries_device_id_notification_devices"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_notification_deliveries")),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_notification_deliveries_state_next_attempt_at",
        "notification_deliveries",
        ["state", "next_attempt_at"],
        schema=SCHEMA,
    )
    op.create_index(
        "ix_notification_deliveries_notification_id",
        "notification_deliveries",
        ["notification_id"],
        schema=SCHEMA,
    )
    op.create_index(
        "ix_notification_deliveries_created_at",
        "notification_deliveries",
        ["created_at"],
        schema=SCHEMA,
    )
    op.create_table(
        "notification_email_queue",
        sa.Column("delivery_id", sa.Uuid(), nullable=False),
        sa.Column("to_address", sa.String(length=320), nullable=False),
        sa.Column("template", sa.String(length=64), nullable=False),
        sa.Column(
            "variables",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("message_id", sa.String(length=255), nullable=True),
        timestamp("created_at", default_now=True),
        sa.ForeignKeyConstraint(
            ["delivery_id"],
            [f"{SCHEMA}.notification_deliveries.id"],
            name=op.f("fk_notification_email_queue_delivery_id_notification_deliveries"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("delivery_id", name=op.f("pk_notification_email_queue")),
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_table("notification_email_queue", schema=SCHEMA)
    op.drop_table("notification_deliveries", schema=SCHEMA)
    op.drop_table("notifications", schema=SCHEMA)
    op.drop_table("notification_channel_preferences", schema=SCHEMA)
    op.drop_table("notification_settings", schema=SCHEMA)
    op.drop_table("notification_devices", schema=SCHEMA)
