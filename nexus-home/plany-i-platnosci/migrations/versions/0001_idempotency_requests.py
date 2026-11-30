# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabela idempotency_requests (architektura-nexus.md, załącznik „Konwencje API”, rozdział „Idempotencja (`Idempotency-Key`)”): odpowiedzi na Idempotency-Key przez 24 h.

Migracje są tylko w przód (expand, data, contract); cofnięcie wdrożenia to wydanie poprzedniej wersji.
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "idempotency_requests",
        sa.Column("caller", sa.Text(), nullable=False),
        sa.Column("method_path", sa.Text(), nullable=False),
        sa.Column("key", sa.Text(), nullable=False),
        sa.Column("request_hash", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("response", postgresql.JSONB()),
        sa.Column("status_code", sa.Integer()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("caller", "method_path", "key"),
        sa.CheckConstraint("status IN ('in_progress', 'done')", name="idempotency_requests_status"),
    )
    with op.get_context().autocommit_block():
        op.create_index(
            "idempotency_requests_created_at",
            "idempotency_requests",
            ["created_at"],
            postgresql_concurrently=True,
        )
