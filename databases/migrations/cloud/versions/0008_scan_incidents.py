# phase: expand
"""Tabela `scan_incidents` w schemacie `app`: dziennik wykryć złośliwego oprogramowania.

Wiersz opisuje jedno wykrycie: konto, plik (`NULL`, gdy plik nie powstał, bo treść odrzucono
przed zapisem), kanał (`webdav`, `api`, `service`, `share`), sygnaturę clamd i podjęte działanie
(`rejected` — treść odrzucona przed zapisem, `deleted` — plik usunięty po zapisie).
"""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None

CREATE_SCAN_INCIDENTS = """
CREATE TABLE app.scan_incidents (
  id uuid PRIMARY KEY,
  user_id text NOT NULL,
  file_id bigint,
  channel text NOT NULL,
  signature text NOT NULL,
  action text NOT NULL,
  detected_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT ck_scan_incidents_channel CHECK (channel IN ('webdav', 'api', 'service', 'share')),
  CONSTRAINT ck_scan_incidents_action CHECK (action IN ('rejected', 'deleted'))
);
CREATE INDEX scan_incidents_user ON app.scan_incidents (user_id, detected_at DESC);
"""


def upgrade() -> None:
    op.execute(CREATE_SCAN_INCIDENTS)


def downgrade() -> None:
    op.execute("DROP TABLE app.scan_incidents")
