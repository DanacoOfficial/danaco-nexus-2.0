# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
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
