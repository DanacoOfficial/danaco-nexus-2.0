# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele event_outbox i processed_events schematu app.

Definicja wzorcowa: architektura-nexus.md, rozdział „Koperta zdarzeń i publikacja”.

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql as pg

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

SCHEMA = "app"
NOW = sa.text("now()")


def upgrade() -> None:
    op.create_table(
        "event_outbox",
        sa.Column("id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("stream", sa.Text, nullable=False),
        sa.Column("envelope", pg.JSONB, nullable=False),
        sa.Column("attempts", sa.Integer, server_default=sa.text("0"), nullable=False),
        sa.Column("last_error", sa.Text, nullable=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        sa.Column("published_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.Index(
            "event_outbox_pending", "created_at", postgresql_where=sa.text("published_at IS NULL")
        ),
        schema=SCHEMA,
    )
    op.create_table(
        "processed_events",
        sa.Column("group_name", sa.Text, primary_key=True),
        sa.Column("event_id", pg.UUID(as_uuid=True), primary_key=True),
        sa.Column("processed_at", sa.TIMESTAMP(timezone=True), server_default=NOW, nullable=False),
        schema=SCHEMA,
    )


def downgrade() -> None:
    connection = op.get_bind()
    for table in ("processed_events", "event_outbox"):
        connection.exec_driver_sql(f"DROP TABLE {SCHEMA}.{table}")
