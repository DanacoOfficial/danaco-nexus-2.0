# phase: expand
"""Rejestr rekordów pominiętych przy imporcie danych Nexus AI (osierocone, konta Free)."""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE import_skipped_records (
          route        text NOT NULL,
          source_id    text NOT NULL,
          reason       text NOT NULL,
          amount       bigint,
          recorded_at  timestamptz NOT NULL DEFAULT now(),
          PRIMARY KEY (route, source_id)
        )
        """
    )
