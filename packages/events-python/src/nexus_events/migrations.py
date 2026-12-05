# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/migrations.py
# Responsibility:   Implements migrations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Migracja Alembic tabeli `account_lifecycle_runs` (uzupełnia `nexus_api_contracts.outbox_migration`)."""

from typing import Any

SCHEMA = "app"


def upgrade(op: Any, schema: str = SCHEMA) -> None:
    import sqlalchemy as sa
    from sqlalchemy.dialects import postgresql

    op.create_table(
        "account_lifecycle_runs",
        sa.Column("deletion_id", postgresql.UUID(as_uuid=False), primary_key=True),
        sa.Column("subject", postgresql.UUID(as_uuid=False), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("counts", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "status IN ('deleted', 'receipt_sent')", name="account_lifecycle_runs_status"
        ),
        schema=schema,
    )


def downgrade(op: Any, schema: str = SCHEMA) -> None:
    op.drop_table("account_lifecycle_runs", schema=schema)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
