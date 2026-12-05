# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Model danych Nexus Home: tabele z rozdziału „Model danych” architektury

Faza: expand
Revision ID: 0001
Revises:
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "account_notice",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=32), nullable=False),
        sa.Column(
            "data",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("source_event_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("dismissed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "kind IN ('credentials_changed', 'payment_failed', 'credits_low', 'credits_exhausted', 'usage_threshold', 'export_ready', 'migrated')",
            name=op.f("ck_account_notice_kind"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_account_notice")),
        sa.UniqueConstraint("source_event_id", name=op.f("uq_account_notice_source_event_id")),
    )
    op.create_index(
        "ix_account_notice_sub_active",
        "account_notice",
        ["sub"],
        unique=False,
        postgresql_where=sa.text("dismissed_at IS NULL"),
    )
    op.create_table(
        "account_profile",
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("company", sa.String(length=200), nullable=True),
        sa.Column("avatar_object_key", sa.Text(), nullable=True),
        sa.Column("avatar_hash", sa.String(length=64), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("sub", name=op.f("pk_account_profile")),
    )
    op.create_table(
        "app_maintenance",
        sa.Column("app_id", sa.String(length=32), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("message", sa.String(length=300), nullable=True),
        sa.Column("until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("set_by", sa.String(length=64), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("app_id", name=op.f("pk_app_maintenance")),
    )
    op.create_table(
        "app_settings",
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("app_id", sa.String(length=32), nullable=False),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column(
            "settings",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("version", sa.BigInteger(), server_default=sa.text("1"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "octet_length(settings::text) <= 16384", name=op.f("ck_app_settings_settings_size")
        ),
        sa.PrimaryKeyConstraint("sub", "app_id", name=op.f("pk_app_settings")),
    )
    op.create_table(
        "app_settings_schema",
        sa.Column("app_id", sa.String(length=32), nullable=False),
        sa.Column("schema_version", sa.Integer(), nullable=False),
        sa.Column("json_schema", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column(
            "registered_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("component_version", sa.String(length=40), nullable=False),
        sa.PrimaryKeyConstraint("app_id", "schema_version", name=op.f("pk_app_settings_schema")),
    )
    op.create_index(
        "ix_app_settings_schema_latest",
        "app_settings_schema",
        ["app_id", sa.literal_column("schema_version DESC")],
        unique=False,
    )
    op.create_table(
        "app_tile_layout",
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("app_id", sa.String(length=32), nullable=False),
        sa.Column("position", sa.SmallInteger(), nullable=False),
        sa.Column("pinned", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("hidden", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("sub", "app_id", name=op.f("pk_app_tile_layout")),
        sa.UniqueConstraint(
            "sub",
            "position",
            deferrable=True,
            initially="DEFERRED",
            name=op.f("uq_app_tile_layout_sub_position"),
        ),
    )
    op.create_table(
        "event_outbox",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("stream", sa.String(length=64), nullable=False),
        sa.Column("envelope", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_event_outbox")),
    )
    op.create_index(
        "ix_event_outbox_unpublished",
        "event_outbox",
        ["created_at"],
        unique=False,
        postgresql_where=sa.text("published_at IS NULL"),
    )
    op.create_table(
        "export_part",
        sa.Column("export_id", sa.Uuid(), nullable=False),
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=12), nullable=False),
        sa.Column("attempts", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('queued', 'building', 'delivered', 'failed')",
            name=op.f("ck_export_part_status"),
        ),
        sa.PrimaryKeyConstraint("export_id", name=op.f("pk_export_part")),
    )
    op.create_index(
        "ix_export_part_pending",
        "export_part",
        ["status"],
        unique=False,
        postgresql_where=sa.text("status IN ('queued', 'failed')"),
    )
    op.create_table(
        "idempotency_record",
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("route", sa.String(length=200), nullable=False),
        sa.Column("key", sa.String(length=128), nullable=False),
        sa.Column("request_hash", sa.LargeBinary(), nullable=False),
        sa.Column("response_status", sa.SmallInteger(), nullable=True),
        sa.Column("response_body", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("sub", "route", "key", name=op.f("pk_idempotency_record")),
    )
    op.create_table(
        "onboarding_state",
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("stage", sa.String(length=16), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "stage IN ('new', 'in_progress', 'completed', 'dismissed')",
            name=op.f("ck_onboarding_state_stage"),
        ),
        sa.PrimaryKeyConstraint("sub", name=op.f("pk_onboarding_state")),
    )
    op.create_table(
        "onboarding_step",
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("step_id", sa.String(length=64), nullable=False),
        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("sub", "step_id", name=op.f("pk_onboarding_step")),
    )
    op.create_table(
        "processed_events",
        sa.Column("group_name", sa.String(length=64), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column(
            "processed_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("group_name", "event_id", name=op.f("pk_processed_events")),
    )
    op.create_table(
        "share_item",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=True),
        sa.Column("text", sa.Text(), nullable=True),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column(
            "files",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_share_item")),
    )
    op.create_index("ix_share_item_expires_at", "share_item", ["expires_at"], unique=False)
    op.create_table(
        "shared_preferences",
        sa.Column("sub", sa.Uuid(), nullable=False),
        sa.Column("theme", sa.String(length=8), server_default="system", nullable=False),
        sa.Column("reduced_motion", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("language", sa.String(length=5), server_default="pl", nullable=False),
        sa.Column(
            "time_zone", sa.String(length=64), server_default="Europe/Warsaw", nullable=False
        ),
        sa.Column("start_app", sa.String(length=32), server_default="home", nullable=False),
        sa.Column("date_format", sa.String(length=16), server_default="dd.mm.rrrr", nullable=False),
        sa.Column("week_start", sa.SmallInteger(), server_default=sa.text("1"), nullable=False),
        sa.Column(
            "single_key_shortcuts", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column(
            "notifications",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("version", sa.BigInteger(), server_default=sa.text("1"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("updated_by", sa.String(length=32), nullable=False),
        sa.CheckConstraint(
            "date_format IN ('dd.mm.rrrr', 'rrrr-mm-dd', 'mm/dd/rrrr')",
            name=op.f("ck_shared_preferences_date_format"),
        ),
        sa.CheckConstraint("language IN ('pl', 'en')", name=op.f("ck_shared_preferences_language")),
        sa.CheckConstraint(
            "theme IN ('system', 'light', 'dark')", name=op.f("ck_shared_preferences_theme")
        ),
        sa.CheckConstraint(
            "week_start IN (1, 6, 7)", name=op.f("ck_shared_preferences_week_start")
        ),
        sa.PrimaryKeyConstraint("sub", name=op.f("pk_shared_preferences")),
    )


def downgrade() -> None:
    op.drop_table("shared_preferences")
    op.drop_index("ix_share_item_expires_at", table_name="share_item")
    op.drop_table("share_item")
    op.drop_table("processed_events")
    op.drop_table("onboarding_step")
    op.drop_table("onboarding_state")
    op.drop_table("idempotency_record")
    op.drop_index(
        "ix_export_part_pending",
        table_name="export_part",
        postgresql_where=sa.text("status IN ('queued', 'failed')"),
    )
    op.drop_table("export_part")
    op.drop_index(
        "ix_event_outbox_unpublished",
        table_name="event_outbox",
        postgresql_where=sa.text("published_at IS NULL"),
    )
    op.drop_table("event_outbox")
    op.drop_table("app_tile_layout")
    op.drop_index("ix_app_settings_schema_latest", table_name="app_settings_schema")
    op.drop_table("app_settings_schema")
    op.drop_table("app_settings")
    op.drop_table("app_maintenance")
    op.drop_table("account_profile")
    op.drop_index(
        "ix_account_notice_sub_active",
        table_name="account_notice",
        postgresql_where=sa.text("dismissed_at IS NULL"),
    )
    op.drop_table("account_notice")
