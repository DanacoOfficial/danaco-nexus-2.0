# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele voice_consents, voices, transcripts i transcript_segments schematu media.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

SCHEMA = "media"
UUID_DEFAULT = sa.text("gen_random_uuid()")
NOW = sa.text("now()")
EMPTY_ARRAY = sa.text("'[]'::jsonb")


def _create_voice_consents() -> None:
    op.create_table(
        "voice_consents",
        sa.Column("id", pg.UUID(as_uuid=True), server_default=UUID_DEFAULT, primary_key=True),
        sa.Column("user_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("speaker_name", sa.Text, nullable=False),
        sa.Column("speaker_is_user", sa.Boolean, nullable=False),
        sa.Column("terms_version", sa.Text, nullable=False),
        sa.Column("statement_accepted", sa.Boolean, nullable=False),
        sa.Column("sample_cloud_file_id", sa.Text, nullable=False),
        sa.Column("user_statement", sa.Text, nullable=False),
        sa.Column("legal_basis", sa.Text, nullable=False),
        sa.Column("granted_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("revoked_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("samples_purged_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Column("retention_until", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.CheckConstraint("legal_basis IN ('art6_1a', 'art9_2a')", name="ck_consents_legal_basis"),
        sa.Index("ix_consents_user", "user_id"),
        schema=SCHEMA,
    )


def _create_voices() -> None:
    op.create_table(
        "voices",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("engine", sa.Text, nullable=False),
        sa.Column("language", sa.Text, nullable=False),
        sa.Column("label", sa.Text, nullable=False),
        sa.Column("kind", sa.Text, nullable=False),
        sa.Column("owner_user_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("consent_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("model_ref", sa.Text, nullable=False),
        sa.Column("sample_rate", sa.Integer, nullable=False),
        sa.Column("latency_class", sa.Text, nullable=False),
        sa.Column("active", sa.Boolean, server_default=sa.true(), nullable=False),
        sa.ForeignKeyConstraint(
            ["consent_id"], [f"{SCHEMA}.voice_consents.id"], name="fk_voices_consent"
        ),
        sa.CheckConstraint("kind IN ('builtin', 'clone')", name="ck_voices_kind"),
        sa.CheckConstraint("latency_class IN ('realtime', 'job')", name="ck_voices_latency_class"),
        sa.CheckConstraint("(kind = 'builtin') = (owner_user_id IS NULL)", name="ck_voices_owner"),
        sa.CheckConstraint("sample_rate > 0", name="ck_voices_sample_rate"),
        schema=SCHEMA,
    )


def _create_transcripts() -> None:
    op.create_table(
        "transcripts",
        sa.Column("id", pg.UUID(as_uuid=True), server_default=UUID_DEFAULT, primary_key=True),
        sa.Column("user_id", pg.UUID(as_uuid=True), nullable=False),
        sa.Column("org_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("source", sa.Text, nullable=False),
        sa.Column("source_cloud_file_id", sa.Text, nullable=True),
        sa.Column("render_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("language", sa.Text, nullable=True),
        sa.Column("language_probability", sa.Numeric, nullable=True),
        sa.Column("duration_ms", sa.Integer, nullable=True),
        sa.Column("engine", sa.Text, nullable=False),
        sa.Column("model", sa.Text, nullable=False),
        sa.Column("diarized", sa.Boolean, server_default=sa.false(), nullable=False),
        sa.Column("status", sa.Text, nullable=False),
        sa.Column("outputs", pg.JSONB, server_default=EMPTY_ARRAY, nullable=False),
        sa.Column("run_id", pg.UUID(as_uuid=True), nullable=True),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["render_id"],
            [f"{SCHEMA}.renders.id"],
            name="fk_transcripts_render",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint("source IN ('cloud', 'render', 'sync')", name="ck_transcripts_source"),
        sa.CheckConstraint(
            "engine IN ('faster-whisper', 'whisperx')", name="ck_transcripts_engine"
        ),
        sa.CheckConstraint(
            "duration_ms IS NULL OR duration_ms >= 0", name="ck_transcripts_duration"
        ),
        sa.Index("ix_transcripts_user_created", "user_id", sa.text("created_at DESC")),
        schema=SCHEMA,
    )


def _create_transcript_segments() -> None:
    op.create_table(
        "transcript_segments",
        sa.Column("transcript_id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("idx", sa.Integer, primary_key=True, autoincrement=False),
        sa.Column("start_ms", sa.Integer, nullable=False),
        sa.Column("end_ms", sa.Integer, nullable=False),
        sa.Column("speaker", sa.Text, nullable=True),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("words", pg.JSONB, nullable=True),
        sa.ForeignKeyConstraint(
            ["transcript_id"],
            [f"{SCHEMA}.transcripts.id"],
            name="fk_segments_transcript",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint("end_ms >= start_ms", name="ck_segments_range"),
        sa.CheckConstraint("start_ms >= 0", name="ck_segments_start"),
        schema=SCHEMA,
    )


def upgrade() -> None:
    _create_voice_consents()
    _create_voices()
    _create_transcripts()
    _create_transcript_segments()


def downgrade() -> None:
    connection = op.get_bind()
    for table in ("transcript_segments", "transcripts", "voices", "voice_consents"):
        connection.exec_driver_sql(f"DROP TABLE {SCHEMA}.{table}")
