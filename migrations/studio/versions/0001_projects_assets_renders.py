"""Tabele projects, assets i renders schematu studio.

Revision ID: 0001
Revises:
"""

from typing import Any

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

SCHEMA = "studio"
UUID_DEFAULT = sa.text("gen_random_uuid()")
NOW = sa.text("now()")
EMPTY_OBJECT = sa.text("'{}'::jsonb")
EMPTY_ARRAY = sa.text("'{}'")


def _quoted(values: tuple[str, ...]) -> str:
    return ", ".join(f"'{value}'" for value in values)


PROJECT_KINDS = ("graphic", "logo", "icon_set", "brand_kit", "photo_edit")
ASSET_KINDS = (
    "source", "generated", "edited", "vector", "icon", "font", "palette", "brand_kit", "export",
    "mask",
)  # fmt: skip
ASSET_ORIGINS = ("upload", "cloud_import", "render", "server_library", "iconify")
RENDER_STATUSES = ("starting", "running", "done", "failed", "cancelled")
RENDER_SOURCES = ("studio", "ai", "agent")


def _owner_columns() -> list[sa.Column[Any]]:
    return [
        sa.Column("user_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", pg.UUID(as_uuid=True), nullable=True),
    ]


def _create_projects() -> None:
    op.create_table(
        "projects",
        sa.Column("id", pg.UUID(as_uuid=True), server_default=UUID_DEFAULT, primary_key=True),
        *_owner_columns(),
        sa.Column("workspace_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("brief", pg.JSONB, server_default=EMPTY_OBJECT, nullable=False),
        sa.Column("document", pg.JSONB, server_default=EMPTY_OBJECT, nullable=False),
        sa.Column("document_version", sa.Integer, server_default="1", nullable=False),
        sa.Column("cloud_path", sa.Text, nullable=False),
        sa.Column("cover_asset_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.CheckConstraint(f"kind IN ({_quoted(PROJECT_KINDS)})", name="ck_projects_kind"),
        sa.CheckConstraint("document_version >= 1", name="ck_projects_document_version"),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_projects_user_updated",
        "projects",
        ["user_id", sa.text("updated_at DESC")],
        schema=SCHEMA,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index("ix_projects_workspace", "projects", ["workspace_id"], schema=SCHEMA)


def _create_assets() -> None:
    op.create_table(
        "assets",
        sa.Column("id", pg.UUID(as_uuid=True), server_default=UUID_DEFAULT, primary_key=True),
        *_owner_columns(),
        sa.Column("project_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("parent_asset_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("origin", sa.Text, nullable=False),
        sa.Column("cloud_path", sa.Text, nullable=False),
        sa.Column("cloud_file_id", sa.Text, nullable=False),
        sa.Column("cloud_etag", sa.Text, nullable=False),
        sa.Column("mime", sa.Text, nullable=False),
        sa.Column("bytes", sa.BigInteger, nullable=False),
        sa.Column("width", sa.Integer, nullable=True),
        sa.Column("height", sa.Integer, nullable=True),
        sa.Column("sha256", sa.CHAR(64), nullable=False),
        sa.Column("ai_generated", sa.Boolean, server_default=sa.false(), nullable=False),
        sa.Column("digital_source_type", sa.Text, nullable=True),
        sa.Column("c2pa_signed", sa.Boolean, server_default=sa.false(), nullable=False),
        sa.Column("license", pg.JSONB, server_default=EMPTY_OBJECT, nullable=False),
        sa.Column("tags", pg.ARRAY(sa.Text), server_default=EMPTY_ARRAY, nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["project_id"], [f"{SCHEMA}.projects.id"], name="fk_assets_project", ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(
            ["parent_asset_id"],
            [f"{SCHEMA}.assets.id"],
            name="fk_assets_parent",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(f"kind IN ({_quoted(ASSET_KINDS)})", name="ck_assets_kind"),
        sa.CheckConstraint(f"origin IN ({_quoted(ASSET_ORIGINS)})", name="ck_assets_origin"),
        sa.CheckConstraint("bytes >= 0", name="ck_assets_bytes"),
        sa.CheckConstraint("sha256 ~ '^[0-9a-f]{64}$'", name="ck_assets_sha256"),
        sa.CheckConstraint("width IS NULL OR width > 0", name="ck_assets_width"),
        sa.CheckConstraint("height IS NULL OR height > 0", name="ck_assets_height"),
        schema=SCHEMA,
    )
    op.create_index("ix_assets_user_project", "assets", ["user_id", "project_id"], schema=SCHEMA)
    op.create_index("ix_assets_user_kind", "assets", ["user_id", "kind"], schema=SCHEMA)
    op.create_index(
        "ux_assets_cloud", "assets", ["user_id", "cloud_file_id"], unique=True, schema=SCHEMA
    )
    op.create_index("ix_assets_sha", "assets", ["user_id", "sha256"], schema=SCHEMA)
    op.create_foreign_key(
        "fk_projects_cover_asset",
        "projects",
        "assets",
        ["cover_asset_id"],
        ["id"],
        source_schema=SCHEMA,
        referent_schema=SCHEMA,
        ondelete="SET NULL",
    )


def _render_columns() -> list[sa.Column[Any]]:
    return [
        sa.Column("id", pg.UUID(as_uuid=True), server_default=UUID_DEFAULT, primary_key=True),
        *_owner_columns(),
        sa.Column("project_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("operation", sa.Text, nullable=False),
        sa.Column("spec_version", sa.Integer, nullable=True),
        sa.Column("job_spec", pg.JSONB, nullable=True),
        sa.Column("params", pg.JSONB, server_default=EMPTY_OBJECT, nullable=False),
        sa.Column(
            "input_asset_ids",
            pg.ARRAY(pg.UUID(as_uuid=True)),
            server_default=EMPTY_ARRAY,
            nullable=False,
        ),
        sa.Column(
            "output_asset_ids",
            pg.ARRAY(pg.UUID(as_uuid=True)),
            server_default=EMPTY_ARRAY,
            nullable=False,
        ),
        sa.Column("target", pg.JSONB, nullable=False),
        sa.Column("status", sa.Text, server_default="starting", nullable=False),
        sa.Column("current_step", sa.Integer, server_default="0", nullable=False),
        sa.Column("progress", sa.Text, nullable=True),
        sa.Column("source_service", sa.Text, server_default="studio", nullable=False),
        sa.Column("source_app", sa.Text, nullable=True),
        sa.Column("run_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("request_id", sa.Text, nullable=False),
        sa.Column("model", sa.Text, nullable=True),
        sa.Column("credits", sa.Integer, server_default="0", nullable=False),
        sa.Column("error_code", sa.Text, nullable=True),
        sa.Column("failed_step", sa.Text, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("finished_at", sa.TIMESTAMP(timezone=True), nullable=True),
    ]


def _create_renders() -> None:
    op.create_table(
        "renders",
        *_render_columns(),
        sa.ForeignKeyConstraint(
            ["project_id"],
            [f"{SCHEMA}.projects.id"],
            name="fk_renders_project",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(f"status IN ({_quoted(RENDER_STATUSES)})", name="ck_renders_status"),
        sa.CheckConstraint(
            f"source_service IN ({_quoted(RENDER_SOURCES)})", name="ck_renders_source_service"
        ),
        sa.CheckConstraint("credits >= 0", name="ck_renders_credits"),
        sa.CheckConstraint("current_step >= 0", name="ck_renders_current_step"),
        schema=SCHEMA,
    )
    op.create_index(
        "ix_renders_user_created",
        "renders",
        ["user_id", sa.text("created_at DESC")],
        schema=SCHEMA,
    )
    op.create_index(
        "ix_renders_active",
        "renders",
        ["status"],
        schema=SCHEMA,
        postgresql_where=sa.text("status IN ('starting', 'running')"),
    )
    op.create_index(
        "ix_renders_run",
        "renders",
        ["run_id"],
        schema=SCHEMA,
        postgresql_where=sa.text("run_id IS NOT NULL"),
    )


def upgrade() -> None:
    _create_projects()
    _create_assets()
    _create_renders()


def downgrade() -> None:
    op.drop_table("renders", schema=SCHEMA)
    op.drop_constraint("fk_projects_cover_asset", "projects", schema=SCHEMA, type_="foreignkey")
    op.drop_table("assets", schema=SCHEMA)
    op.drop_table("projects", schema=SCHEMA)
