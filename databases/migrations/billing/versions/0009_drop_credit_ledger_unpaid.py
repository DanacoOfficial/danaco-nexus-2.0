# phase: contract
"""Usunięcie kolumny `credit_ledger.unpaid`: stanu „nieopłacone” nie ma (rozliczenia, reguła salda nieujemnego)."""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("credit_ledger_unpaid_not_negative", "credit_ledger", type_="check")
    op.drop_column("credit_ledger", "unpaid")
