# phase: contract
"""Usunięcie tabeli `import_skipped_records`: importu danych z Nexusa 1.0 nie ma (ADR 0010)."""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_table("import_skipped_records")
