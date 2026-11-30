# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Księga kredytów: saldo konta rozliczeniowego i dopisywana lista ruchów."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

LEDGER_REASONS = (
    "opening_balance",
    "plan",
    "renewal",
    "test_account",
    "top_up",
    "charge",
    "correction",
)
LEDGER_REF_TYPES = ("run", "task", "tool", "quick_action", "stripe", "migration")


def _in_list(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(value) for value in values)})"


def upgrade() -> None:
    op.create_table(
        "credit_balances",
        sa.Column("billing_account_sub", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("balance", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("granted", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column("used", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint("balance >= 0", name="credit_balances_balance_not_negative"),
    )
    op.create_table(
        "credit_ledger",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("billing_account_sub", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("actor_sub", postgresql.UUID(as_uuid=True)),
        sa.Column("delta", sa.BigInteger(), nullable=False),
        sa.Column("balance_after", sa.BigInteger(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("service", sa.Text()),
        sa.Column("ref_type", sa.Text()),
        sa.Column("ref_id", sa.Text()),
        sa.Column("reservation_id", postgresql.UUID(as_uuid=True)),
        sa.Column("idempotency_key", postgresql.UUID(as_uuid=True), unique=True),
        sa.Column("stripe_object_id", sa.Text(), unique=True),
        sa.Column("unpaid", sa.BigInteger(), nullable=False, server_default="0"),
        sa.Column(
            "details", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint("balance_after >= 0", name="credit_ledger_balance_after_not_negative"),
        sa.CheckConstraint("unpaid >= 0", name="credit_ledger_unpaid_not_negative"),
        sa.CheckConstraint(_in_list("reason", LEDGER_REASONS), name="credit_ledger_reason"),
        sa.CheckConstraint(
            f"ref_type IS NULL OR {_in_list('ref_type', LEDGER_REF_TYPES)}",
            name="credit_ledger_ref_type",
        ),
    )
    op.create_index(
        "credit_ledger_account",
        "credit_ledger",
        ["billing_account_sub", sa.text("created_at DESC")],
    )
    op.create_index(
        "credit_ledger_opening_balance",
        "credit_ledger",
        ["billing_account_sub"],
        unique=True,
        postgresql_where=sa.text("reason = 'opening_balance'"),
    )
    # Księga jest tylko dopisywana: korekta to nowy wpis `correction`.
    op.execute(
        """
        DO $$
        DECLARE grantee_name text;
        BEGIN
            FOR grantee_name IN
                SELECT DISTINCT grantee FROM information_schema.table_privileges
                WHERE table_schema = 'public' AND table_name = 'credit_ledger'
                  AND privilege_type IN ('UPDATE', 'DELETE', 'TRUNCATE')
                  AND grantee <> current_user
            LOOP
                EXECUTE format(
                    'REVOKE UPDATE, DELETE, TRUNCATE ON credit_ledger FROM %s',
                    CASE WHEN grantee_name = 'PUBLIC' THEN 'PUBLIC' ELSE quote_ident(grantee_name) END
                );
            END LOOP;
        END $$
        """
    )
