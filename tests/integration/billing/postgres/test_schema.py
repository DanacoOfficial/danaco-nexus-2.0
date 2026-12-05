# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/postgres/test_schema.py
# Responsibility:   Implements test_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Schemat bazy po `alembic upgrade head`: tabele modelu danych, kolumny i uprawnienia roli aplikacji."""

import pytest
from postgres_cluster import APP_ROLE, DATABASE, Cluster

pytestmark = pytest.mark.postgres

PAYMENT_TABLES = {
    "plans", "stripe_customers", "subscriptions", "subscription_items", "coupons",
    "stripe_events", "invoices", "credit_notes", "credit_balances", "credit_ledger",
    "credit_ledger_history", "credit_reservations", "credit_charged_tool_calls",
    "idempotency_requests", "import_skipped_records", "funnel_test_accounts", "funnel_entry_sources", "funnel_events",
    "margin_parameters",
}  # fmt: skip
ENTITLEMENT_TABLES = {
    "entitlement_features", "subject_entitlements", "entitlement_overrides",
    "account_projection", "org_roles", "limit_reservations", "usage_counters",
    "processed_events", "event_outbox",
}  # fmt: skip


def columns(cluster: Cluster, table: str) -> set[str]:
    rows = cluster.psql(
        "-c",
        "SELECT column_name FROM information_schema.columns"
        f" WHERE table_schema = 'public' AND table_name = '{table}'",
        database=DATABASE,
    )
    return set(rows.split())


def test_schema_contains_exactly_the_documented_tables(migrated: Cluster) -> None:
    rows = migrated.psql(
        "-c", "SELECT tablename FROM pg_tables WHERE schemaname = 'public'", database=DATABASE
    )
    assert set(rows.split()) == PAYMENT_TABLES | ENTITLEMENT_TABLES | {"alembic_version"}


@pytest.mark.parametrize(
    ("table", "expected"),
    [
        ("plans", {"limits", "level", "sort_order", "upgrade_to", "catalog_version"}),
        ("processed_events", {"group_name", "event_id", "processed_at"}),
        (
            "event_outbox",
            {"id", "stream", "envelope", "attempts", "last_error", "created_at", "published_at"},
        ),
        ("subscriptions", {"consents"}),
        ("stripe_events", {"source"}),
        ("invoices", {"ksef_number", "ksef_status"}),
        ("limit_reservations", {"id", "sub", "metric", "amount", "state", "idempotency_key"}),
        ("usage_counters", {"sub", "metric", "component", "period_start", "value"}),
    ],
)
def test_table_has_documented_columns(migrated: Cluster, table: str, expected: set[str]) -> None:
    assert expected <= columns(migrated, table)


@pytest.mark.parametrize("table", ["credit_ledger", "credit_ledger_history"])
@pytest.mark.parametrize("privilege", ["UPDATE", "DELETE"])
def test_app_role_cannot_rewrite_ledgers(migrated: Cluster, table: str, privilege: str) -> None:
    granted = migrated.psql(
        "-c",
        f"SELECT has_table_privilege('{APP_ROLE}', '{table}', '{privilege}')",
        database=DATABASE,
    ).strip()
    assert granted == "f"


@pytest.mark.parametrize("table", ["credit_ledger", "credit_ledger_history"])
def test_app_role_can_insert_and_read_ledgers(migrated: Cluster, table: str) -> None:
    for privilege in ("INSERT", "SELECT"):
        granted = migrated.psql(
            "-c",
            f"SELECT has_table_privilege('{APP_ROLE}', '{table}', '{privilege}')",
            database=DATABASE,
        ).strip()
        assert granted == "t"


def test_premium_plan_requires_active_account(migrated: Cluster) -> None:
    migrated.psql(
        "-c",
        "INSERT INTO plans (code, name, level, sort_order) VALUES ('premium_probe', 'p', 'premium', 1)",
        database=DATABASE,
    )
    insert = (
        "INSERT INTO subject_entitlements (sub, plan, active, tier_code, state) VALUES"
        " ('00000000-0000-0000-0000-0000000000f1', 'premium', false, 'premium_probe', 'free')"
    )
    with pytest.raises(Exception, match="exit status"):
        migrated.psql("-c", insert, database=DATABASE)
    migrated.psql("-c", "DELETE FROM plans WHERE code = 'premium_probe'", database=DATABASE)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
