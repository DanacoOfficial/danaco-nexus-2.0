# phase: expand
"""Tabela `upload_sessions` w schemacie `app`: sesje przesyłania kawałkami.

Kawałki leżą w folderze przesyłania Nextclouda (chunking v2); wiersz wiąże sesję z kontem,
ścieżką docelową, zadeklarowanym rozmiarem i terminem ważności. Nextcloud sam usuwa porzucone
foldery przesyłania, a usługa usuwa przeterminowane wiersze konta przy starcie nowej sesji.
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

SCHEMA = "app"


def upgrade() -> None:
    op.create_table(
        "upload_sessions",
        sa.Column("upload_id", sa.Uuid(), primary_key=True),
        sa.Column("sub", sa.Text(), nullable=False),
        sa.Column("path", sa.Text(), nullable=False),
        sa.Column("size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("chunk_size", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        schema=SCHEMA,
    )
    op.create_index(
        "upload_sessions_sub_expires", "upload_sessions", ["sub", "expires_at"], schema=SCHEMA
    )


def downgrade() -> None:
    op.drop_index("upload_sessions_sub_expires", table_name="upload_sessions", schema=SCHEMA)
    op.drop_table("upload_sessions", schema=SCHEMA)
