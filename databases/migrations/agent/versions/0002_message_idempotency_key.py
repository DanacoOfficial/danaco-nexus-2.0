# phase: expand
"""Klucz idempotencji wysyłki `POST /api/agent/v1/runs` w wiadomościach, unikalny w rozmowie."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("messages", sa.Column("idempotency_key", sa.String(length=200), nullable=True))
    op.create_index(
        "ux_messages_conversation_idempotency",
        "messages",
        ["conversation_id", "idempotency_key"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_index("ux_messages_conversation_idempotency", table_name="messages")
    op.drop_column("messages", "idempotency_key")
