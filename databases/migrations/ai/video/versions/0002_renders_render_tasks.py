# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele renders i render_tasks schematu media.

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SCHEMA = "media"
UUID_DEFAULT = sa.text("gen_random_uuid()")
NOW = sa.text("now()")
EMPTY_OBJECT = sa.text("'{}'::jsonb")
EMPTY_ARRAY = sa.text("'[]'::jsonb")

JOB_TYPES = (
    "'media.render', 'media.probe', 'media.preview', 'media.operation', "
    "'audio.speech', 'audio.transcribe', 'audio.music', 'audio.composition'"
)


def _create_renders() -> None:
    op.create_table(
        "renders",
        sa.Column("id", pg.UUID(as_uuid=True), server_default=UUID_DEFAULT, primary_key=True),
        sa.Column("project_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("user_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("billing_account_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("job_type", sa.Text, nullable=False),
        sa.Column("service", sa.Text, nullable=False),
        sa.Column("timeline_version", sa.Integer, nullable=True),
        sa.Column("preset", sa.Text, nullable=False),
        sa.Column("params", pg.JSONB, server_default=EMPTY_OBJECT, nullable=False),
        sa.Column("status", sa.Text, server_default="starting", nullable=False),
        sa.Column("progress", sa.Numeric, nullable=True),
        sa.Column("outputs", pg.JSONB, server_default=EMPTY_ARRAY, nullable=False),
        sa.Column("metrics", pg.JSONB, server_default=EMPTY_OBJECT, nullable=False),
        sa.Column("credits_estimated", sa.Integer, server_default="0", nullable=False),
        sa.Column("credits_charged", sa.Integer, server_default="0", nullable=False),
        sa.Column("machine_seconds", sa.Numeric, nullable=True),
        sa.Column("error_code", sa.Text, nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("queued_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("finished_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id"],
            [f"{SCHEMA}.projects.id"],
            name="fk_renders_project",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint("kind IN ('render', 'operation', 'preview')", name="ck_renders_kind"),
        sa.CheckConstraint(f"job_type IN ({JOB_TYPES})", name="ck_renders_job_type"),
        sa.CheckConstraint("service IN ('video')", name="ck_renders_service"),
        sa.CheckConstraint(
            "status IN ('starting', 'running', 'succeeded', 'failed', 'cancelled')",
            name="ck_renders_status",
        ),
        sa.CheckConstraint(
            "credits_estimated >= 0 AND credits_charged >= 0", name="ck_renders_credits"
        ),
        sa.Index("ix_renders_user_status", "user_id", "status"),
        sa.Index("ix_renders_project", "project_id", sa.text("queued_at DESC")),
        schema=SCHEMA,
    )


def _create_render_tasks() -> None:
    op.create_table(
        "render_tasks",
        sa.Column("render_id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("seq", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column("task_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("agent_kind", sa.Text, nullable=False),
        sa.Column("program", sa.Text, nullable=True),
        sa.Column("tool", sa.Text, nullable=True),
        sa.Column("status", sa.Text, server_default="starting", nullable=False),
        sa.Column("output_file_refs", pg.JSONB, server_default=EMPTY_ARRAY, nullable=False),
        sa.Column("credits_charged", sa.Integer, server_default="0", nullable=False),
        sa.Column("error_code", sa.Text, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("finished_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["render_id"],
            [f"{SCHEMA}.renders.id"],
            name="fk_render_tasks_render",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint("agent_kind IN ('program', 'tool')", name="ck_render_tasks_agent_kind"),
        sa.CheckConstraint(
            "status IN ('starting', 'running', 'completed', 'failed', 'cancelled')",
            name="ck_render_tasks_status",
        ),
        sa.CheckConstraint(
            "(agent_kind = 'program' AND program IS NOT NULL)"
            " OR (agent_kind = 'tool' AND tool IS NOT NULL)",
            name="ck_render_tasks_target",
        ),
        sa.CheckConstraint("credits_charged >= 0", name="ck_render_tasks_credits"),
        sa.Index("uq_render_tasks_task", "task_id", unique=True),
        sa.Index(
            "ix_render_tasks_open",
            "status",
            postgresql_where=sa.text("status IN ('starting', 'running')"),
        ),
        schema=SCHEMA,
    )


def upgrade() -> None:
    _create_renders()
    _create_render_tasks()


def downgrade() -> None:
    connection = op.get_bind()
    for table in ("render_tasks", "renders"):
        connection.exec_driver_sql(f"DROP TABLE {SCHEMA}.{table}")
