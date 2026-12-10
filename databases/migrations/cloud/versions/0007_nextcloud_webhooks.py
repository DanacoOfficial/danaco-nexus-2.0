# phase: expand
"""Tabele odbioru webhooków Nextclouda w schemacie `app`.

`nextcloud_webhook_receipts` zapisuje klucz każdego przyjętego webhooka (typ, `fileid`, `etag`
albo czas), więc powtórzony webhook nie tworzy drugiego zdarzenia; wpisy starsze niż 8 dni
usuwa sprzątanie. `nextcloud_file_state` zapisuje ostatni znany `etag` pliku, z którego odbiór
bierze `previous_etag` zdarzenia `cloud.file.updated`.
"""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None

CREATE_WEBHOOK_TABLES = """
CREATE TABLE app.nextcloud_webhook_receipts (
  nextcloud_event_key text PRIMARY KEY,
  received_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX nextcloud_webhook_receipts_age ON app.nextcloud_webhook_receipts (received_at);
CREATE TABLE app.nextcloud_file_state (
  file_id bigint PRIMARY KEY,
  user_id text NOT NULL,
  etag text NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now()
);
"""


def upgrade() -> None:
    op.execute(CREATE_WEBHOOK_TABLES)


def downgrade() -> None:
    op.execute("DROP TABLE app.nextcloud_file_state")
    op.execute("DROP TABLE app.nextcloud_webhook_receipts")
