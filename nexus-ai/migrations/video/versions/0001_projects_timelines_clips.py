# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele projects, timelines i clips schematu media.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SCHEMA = "media"
UUID_DEFAULT = sa.text("gen_random_uuid()")
NOW = sa.text("now()")


def _create_projects() -> None:
    op.create_table(
        "projects",
        sa.Column("id", pg.UUID(as_uuid=True), server_default=UUID_DEFAULT, primary_key=True),
        sa.Column("user_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("aspect", sa.Text, nullable=True),
        sa.Column("width", sa.Integer, nullable=True),
        sa.Column("height", sa.Integer, nullable=True),
        sa.Column("fps", sa.Integer, nullable=True),
        sa.Column("timeline_version", sa.Integer, server_default="1", nullable=False),
        sa.Column("template_id", sa.Text, nullable=True),
        sa.Column("cloud_folder", sa.Text, nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.CheckConstraint("kind IN ('video')", name="ck_projects_kind"),
        sa.CheckConstraint(
            "kind = 'audio' OR (aspect IS NOT NULL AND width > 0 AND height > 0 AND fps > 0)",
            name="ck_projects_video_format",
        ),
        sa.CheckConstraint("timeline_version >= 1", name="ck_projects_timeline_version"),
        sa.Index(
            "ix_projects_user_updated",
            "user_id",
            sa.text("updated_at DESC"),
            postgresql_where=sa.text("deleted_at IS NULL"),
        ),
        schema=SCHEMA,
    )


def _create_timelines() -> None:
    op.create_table(
        "timelines",
        sa.Column("project_id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("version", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column("doc", pg.JSONB, nullable=False),
        sa.Column("schema_version", sa.Integer, nullable=False),
        sa.Column("created_by", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"],
            [f"{SCHEMA}.projects.id"],
            name="fk_timelines_project",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint("jsonb_typeof(doc) = 'object'", name="ck_timelines_doc_object"),
        sa.CheckConstraint("version >= 1", name="ck_timelines_version"),
        schema=SCHEMA,
    )


def _create_clips() -> None:
    op.create_table(
        "clips",
        sa.Column("id", pg.UUID(as_uuid=True), server_default=UUID_DEFAULT, primary_key=True),
        sa.Column("project_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("source", sa.Text, nullable=False),
        sa.Column("cloud_file_id", sa.Text, nullable=True),
        sa.Column("cloud_etag", sa.Text, nullable=True),
        sa.Column("library_path", sa.Text, nullable=True),
        sa.Column("media_kind", sa.Text, nullable=False),
        sa.Column("duration_ms", sa.Integer, nullable=True),
        sa.Column("width", sa.Integer, nullable=True),
        sa.Column("height", sa.Integer, nullable=True),
        sa.Column("fps", sa.Numeric, nullable=True),
        sa.Column("has_audio", sa.Boolean, server_default=sa.false(), nullable=False),
        sa.Column("probe", pg.JSONB, server_default=sa.text("'{}'::jsonb"), nullable=False),
        sa.Column("sha256", sa.Text, nullable=True),
        sa.Column("status", sa.Text, server_default="probing", nullable=False),
        sa.ForeignKeyConstraint(
            ["project_id"], [f"{SCHEMA}.projects.id"], name="fk_clips_project", ondelete="CASCADE"
        ),
        sa.CheckConstraint("source IN ('cloud', 'library', 'generated')", name="ck_clips_source"),
        sa.CheckConstraint("media_kind IN ('image', 'video', 'audio')", name="ck_clips_media_kind"),
        sa.CheckConstraint("status IN ('ready', 'probing', 'missing')", name="ck_clips_status"),
        sa.CheckConstraint("duration_ms IS NULL OR duration_ms >= 0", name="ck_clips_duration"),
        sa.Index("ix_clips_project", "project_id"),
        sa.Index("ix_clips_cloud", "user_id", "cloud_file_id"),
        schema=SCHEMA,
    )


def upgrade() -> None:
    _create_projects()
    _create_timelines()
    _create_clips()


def downgrade() -> None:
    connection = op.get_bind()
    for table in ("clips", "timelines", "projects"):
        connection.exec_driver_sql(f"DROP TABLE {SCHEMA}.{table}")
