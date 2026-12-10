# phase: expand
"""Tabela `cloud_accounts` w schemacie `app`: konto Nextcloud użytkownika Nexusa (uid = `sub`).

Hasło konta Nextcloud zna wyłącznie `nexus-cloud` i przechowuje je zaszyfrowane AES-256-GCM
(`password_enc` = 12 bajtów nonce i szyfrogram, dane dodatkowe = `sub`); użytkownik loguje się
do Nextclouda przez `user_oidc`, a urządzenia dostają osobne hasła aplikacji.
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

SCHEMA = "app"


def upgrade() -> None:
    op.create_table(
        "cloud_accounts",
        sa.Column("sub", sa.Text(), primary_key=True),
        sa.Column("password_enc", sa.LargeBinary(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        schema=SCHEMA,
    )


def downgrade() -> None:
    op.drop_table("cloud_accounts", schema=SCHEMA)
