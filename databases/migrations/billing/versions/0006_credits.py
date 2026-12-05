# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Rezerwacje kredytów, rozliczone wywołania narzędzi i historia ruchów z Nexus AI (tylko dopisywanie)."""

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

APPEND_ONLY_TABLES = ("credit_ledger_history",)

STATEMENTS = (
    """
    CREATE TABLE credit_reservations (
      id                    uuid PRIMARY KEY,
      billing_account_sub   uuid NOT NULL,
      actor_sub             uuid NOT NULL,
      service               text NOT NULL,
      kind                  text NOT NULL CHECK (kind IN ('run', 'task', 'tool', 'quick_action')),
      ref_id                text NOT NULL,
      hold                  bigint NOT NULL CHECK (hold >= 1),
      pending_cost          bigint NOT NULL DEFAULT 0,
      charged               bigint NOT NULL DEFAULT 0,
      run_cap               bigint NOT NULL DEFAULT 0,
      limit_reservation_id  uuid REFERENCES limit_reservations (id),
      status                text NOT NULL CHECK (status IN ('active', 'closed', 'released', 'expired')),
      expires_at            timestamptz NOT NULL,
      created_at            timestamptz NOT NULL DEFAULT now(),
      closed_at             timestamptz,
      UNIQUE (service, kind, ref_id)
    )
    """,
    """
    CREATE TABLE credit_charged_tool_calls (
      reservation_id   uuid NOT NULL REFERENCES credit_reservations (id),
      tool_call_id     text NOT NULL,
      ledger_entry_id  uuid NOT NULL REFERENCES credit_ledger (id),
      PRIMARY KEY (reservation_id, tool_call_id)
    )
    """,
    """
    CREATE TABLE credit_ledger_history (
      id                   uuid PRIMARY KEY,
      billing_account_sub  uuid NOT NULL,
      delta                bigint NOT NULL,
      balance_after        bigint NOT NULL,
      reason               text NOT NULL,
      description          text NOT NULL DEFAULT '',
      ref_id               text,
      stripe_key           text UNIQUE,
      source               text NOT NULL,
      source_id            text NOT NULL,
      created_at           timestamptz NOT NULL,
      UNIQUE (source, source_id)
    )
    """,
    """
    CREATE INDEX credit_reservations_active ON credit_reservations (billing_account_sub, kind)
    WHERE status = 'active'
    """,
    "CREATE INDEX credit_reservations_expiry ON credit_reservations (expires_at) WHERE status = 'active'",
    """
    ALTER TABLE credit_ledger ADD CONSTRAINT credit_ledger_reservation_id_fkey
    FOREIGN KEY (reservation_id) REFERENCES credit_reservations (id)
    """,
    """
    CREATE INDEX credit_ledger_history_account
    ON credit_ledger_history (billing_account_sub, created_at DESC)
    """,
)

# Rola aplikacji ma nazwę zależną od środowiska, więc uprawnienia domyślne nadane przy tworzeniu
# tabel odbiera się wszystkim rolom poza właścicielem: księga jest tylko dopisywana.
REVOKE_UPDATE_AND_DELETE = """
DO $$
DECLARE grantee_name text;
BEGIN
  FOR grantee_name IN
    SELECT DISTINCT grantee FROM information_schema.role_table_grants
    WHERE table_schema = 'public' AND table_name = ANY (%(tables)s)
      AND privilege_type IN ('UPDATE', 'DELETE', 'TRUNCATE') AND grantee <> current_user
  LOOP
    EXECUTE format('REVOKE UPDATE, DELETE, TRUNCATE ON %(list)s FROM %%I', grantee_name);
  END LOOP;
END $$
"""


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)
    tables = "ARRAY[" + ", ".join(f"'{name}'" for name in APPEND_ONLY_TABLES) + "]"
    op.execute(REVOKE_UPDATE_AND_DELETE % {"tables": tables, "list": ", ".join(APPEND_ONLY_TABLES)})
