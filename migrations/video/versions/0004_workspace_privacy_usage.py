"""Tabele workspace_links, privacy_requests, audit_log i usage_outbox schematu media.

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

SCHEMA = "media"
NOW = sa.text("now()")
EMPTY_OBJECT = sa.text("'{}'::jsonb")


def _create_workspace_links() -> None:
    op.create_table(
        "workspace_links",
        sa.Column("workspace_id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("service", sa.Text, primary_key=True),
        sa.Column("resource_type", sa.Text, primary_key=True),
        sa.Column("resource_id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("owner_user_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("attached_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint("service IN ('video', 'audio')", name="ck_links_service"),
        sa.CheckConstraint(
            "resource_type IN ('project', 'render', 'transcript')", name="ck_links_resource_type"
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_links_resource",
        "workspace_links",
        ["service", "resource_type", "resource_id"],
        schema=SCHEMA,
    )


def _create_privacy_requests() -> None:
    op.create_table(
        "privacy_requests",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("service", sa.Text, nullable=False),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("user_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.Text, nullable=False),
        sa.Column("counts", pg.JSONB, server_default=EMPTY_OBJECT, nullable=False),
        sa.Column("received_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("finished_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.CheckConstraint("service IN ('video', 'audio')", name="ck_privacy_service"),
        sa.CheckConstraint("kind IN ('deletion', 'export')", name="ck_privacy_kind"),
        sa.UniqueConstraint("id", "service", name="uq_privacy_requests_id_service"),
        schema=SCHEMA,
    )


def _create_audit_log() -> None:
    op.create_table(
        "audit_log",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("time", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("component", sa.Text, nullable=False),
        sa.Column("action", sa.Text, nullable=False),
        sa.Column("outcome", sa.Text, nullable=False),
        sa.Column("actor_type", sa.Text, nullable=False),
        sa.Column("actor_id", sa.Text, nullable=True),
        sa.Column("subject_sub", sa.Text, nullable=True),
        sa.Column("org_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("run_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("request_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("target_type", sa.Text, nullable=True),
        sa.Column("target_id", sa.Text, nullable=True),
        sa.Column("details", pg.JSONB, server_default=EMPTY_OBJECT, nullable=False),
        sa.Column("ip_prefix", pg.CIDR, nullable=True),
        sa.Column("auth_context", pg.JSONB, nullable=True),
        sa.Column("prev_hash", sa.LargeBinary, nullable=False),
        sa.Column("entry_hash", sa.LargeBinary, nullable=False),
        sa.Column("forwarded_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.CheckConstraint("component IN ('video', 'audio')", name="ck_audit_component"),
        sa.CheckConstraint("outcome IN ('success', 'denied', 'failed')", name="ck_audit_outcome"),
        sa.CheckConstraint(
            "actor_type IN ('user', 'agent_run', 'operator', 'system')", name="ck_audit_actor_type"
        ),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_audit_subject",
        "audit_log",
        ["subject_sub", sa.text("time DESC")],
        schema=SCHEMA,
    )
    op.create_index("ix_audit_action", "audit_log", ["action", "time"], schema=SCHEMA)
    op.create_index(
        "ix_audit_pending",
        "audit_log",
        ["time"],
        schema=SCHEMA,
        postgresql_where=sa.text("forwarded_at IS NULL"),
    )


def _create_usage_outbox() -> None:
    op.create_table(
        "usage_outbox",
        sa.Column("id", sa.BigInteger, primary_key=True, autoincrement=True),
        sa.Column("idempotency_key", sa.Text, nullable=False),
        sa.Column("reservation_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("billing_account_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("service", sa.Text, nullable=False),
        sa.Column("route", sa.Text, nullable=False),
        sa.Column("units", pg.JSONB, nullable=False),
        sa.Column("run_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("conversation_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("reported_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("attempts", sa.Integer, server_default=sa.text("0"), nullable=False),
        sa.Column("billing_usage_id", sa.Text, nullable=True),
        sa.CheckConstraint("service = 'audio'", name="ck_usage_service"),
        sa.CheckConstraint("route IN ('speech', 'transcriptions')", name="ck_usage_route"),
        sa.UniqueConstraint("idempotency_key", name="uq_usage_key"),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_usage_pending",
        "usage_outbox",
        ["reported_at"],
        schema=SCHEMA,
        postgresql_where=sa.text("reported_at IS NULL"),
    )


def upgrade() -> None:
    _create_workspace_links()
    _create_privacy_requests()
    _create_audit_log()
    _create_usage_outbox()


def downgrade() -> None:
    op.drop_table("usage_outbox", schema=SCHEMA)
    op.drop_table("audit_log", schema=SCHEMA)
    op.drop_table("privacy_requests", schema=SCHEMA)
    op.drop_table("workspace_links", schema=SCHEMA)
