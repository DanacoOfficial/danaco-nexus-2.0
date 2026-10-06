# phase: expand
"""Tabele szyny zdarzeń `event_outbox` i `processed_events` w schemacie `app` (zał. A.5)."""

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
