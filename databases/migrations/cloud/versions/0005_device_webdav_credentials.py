# phase: expand
"""Tabela `device_webdav_credentials` w schemacie `app`: hasła aplikacji Nextclouda urządzeń.

Wiersz opisuje hasło aplikacji wydane jednemu urządzeniu konta. Kolumna `app_password_enc`
zawiera 12 bajtów nonce i szyfrogram AES-256-GCM hasła (dane dodatkowe = `id` wiersza), bo
cofnięcie przez API OCS Nextclouda wymaga samego hasła aplikacji.
"""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None

CREATE_DEVICE_CREDENTIALS = """
CREATE TABLE app.device_webdav_credentials (
  id uuid PRIMARY KEY,
  user_id text NOT NULL REFERENCES app.cloud_accounts (sub) ON DELETE CASCADE,
  device_id uuid NOT NULL,
  nextcloud_token_id integer,
  token_name text NOT NULL UNIQUE,
  app_password_enc bytea NOT NULL,
  issued_at timestamptz NOT NULL DEFAULT now(),
  revoke_requested_at timestamptz,
  revoked_at timestamptz
);
CREATE INDEX device_webdav_credentials_device
  ON app.device_webdav_credentials (user_id, device_id);
"""


def upgrade() -> None:
    op.execute(CREATE_DEVICE_CREDENTIALS)


def downgrade() -> None:
    op.execute("DROP TABLE app.device_webdav_credentials")
