# phase: expand
"""Tabela `storage_usage_reports` w schemacie `app`: ostatni pomiar składowej `cloud` konta.

Wiersz zawiera zajętość konta Nextcloud (`quota-used-bytes`), rozbicie na źródła (`breakdown`),
czas pomiaru oraz pola raportu do `nexus-billing` i kwoty Nextclouda, które wypełnią moduł raportu
i kwota dynamiczna. Klucz `user_id` jest identyfikatorem konta (`sub`) z tabeli `cloud_accounts`.
"""

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

CREATE_STORAGE_USAGE_REPORTS = """
CREATE TABLE app.storage_usage_reports (
  user_id text PRIMARY KEY REFERENCES app.cloud_accounts (sub) ON DELETE CASCADE,
  nextcloud_uid text NOT NULL,
  measured_bytes bigint NOT NULL,
  measured_at timestamptz NOT NULL,
  breakdown jsonb NOT NULL DEFAULT '{}'::jsonb,
  reported_bytes bigint,
  reported_at timestamptz,
  pending_since timestamptz,
  quota_bytes bigint,
  quota_applied_at timestamptz,
  quota_pending_since timestamptz
);
CREATE INDEX storage_usage_reports_pending
  ON app.storage_usage_reports (pending_since) WHERE pending_since IS NOT NULL;
"""


def upgrade() -> None:
    op.execute(CREATE_STORAGE_USAGE_REPORTS)


def downgrade() -> None:
    op.execute("DROP TABLE app.storage_usage_reports")
