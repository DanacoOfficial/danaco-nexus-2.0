# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele szyny zdarzeń `event_outbox` i `processed_events` w schemacie `app`.

Definicja zgodna z rozdziałem „Koperta zdarzeń i publikacja” w architektura-nexus.md.
"""

from alembic import op
from nexus_api_contracts import outbox_migration

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    outbox_migration.upgrade(op)


def downgrade() -> None:
    outbox_migration.downgrade(op)
