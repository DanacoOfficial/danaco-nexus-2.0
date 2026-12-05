# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/api-contracts-python/src/nexus_api_contracts/outbox_migration.py
# Responsibility:   Implements outbox_migration.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wzorcowa migracja Alembic tabel `event_outbox` i `processed_events` (overview.md, załącznik „Koperta zdarzeń i publikacja”).

Wywołanie z migracji składnika: `from nexus_api_contracts.outbox_migration import upgrade, downgrade`
i `upgrade(op)` w funkcji `upgrade()` rewizji. Wymaga zależności opcjonalnej `migrations`.
"""

from typing import Any

SCHEMA = "app"


def upgrade(op: Any, schema: str = SCHEMA) -> None:
    import sqlalchemy as sa
    from sqlalchemy.dialects import postgresql

    op.create_table(
        "event_outbox",
        sa.Column("id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("stream", sa.Text(), nullable=False),
        sa.Column("envelope", postgresql.JSONB(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text()),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        schema=schema,
    )
    op.create_index(
        "event_outbox_pending",
        "event_outbox",
        ["created_at"],
        schema=schema,
        postgresql_where=sa.text("published_at IS NULL"),
    )
    op.create_table(
        "processed_events",
        sa.Column("group_name", sa.Text(), nullable=False),
        sa.Column("event_id", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column(
            "processed_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("group_name", "event_id"),
        schema=schema,
    )


def downgrade(op: Any, schema: str = SCHEMA) -> None:
    op.drop_table("processed_events", schema=schema)
    op.drop_index("event_outbox_pending", table_name="event_outbox", schema=schema)
    op.drop_table("event_outbox", schema=schema)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
