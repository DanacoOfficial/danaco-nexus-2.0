# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/postgres/test_entitlement_models.py
# Responsibility:   Implements test_entitlement_models.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Modele tabel uprawnień wobec schematu z `alembic upgrade head` na PostgreSQL 18."""

import pytest
from nexus_billing.entitlements import models
from nexus_billing.models import Base
from postgres_cluster import DATABASE, Cluster, alembic

pytestmark = pytest.mark.postgres

ENTITLEMENT_TABLES = {
    "entitlement_features", "subject_entitlements", "entitlement_overrides",
    "account_projection", "limit_reservations", "usage_counters",
}  # fmt: skip
SUB = "00000000-0000-0000-0000-0000000000a1"
OTHER_SUB = "00000000-0000-0000-0000-0000000000a2"
KEY = "00000000-0000-0000-0000-0000000000b1"


def run(cluster: Cluster, statement: str) -> str:
    return cluster.psql("-c", statement, database=DATABASE)


def rejected(cluster: Cluster, statement: str) -> bool:
    try:
        run(cluster, statement)
    except Exception:  # noqa: BLE001 - psql kończy się kodem błędu przy naruszeniu ograniczenia
        return True
    return False


def test_models_cover_entitlement_tables_and_plans() -> None:
    key = [column.name for column in models.UsageCounter.__mapper__.primary_key]
    assert key == ["sub", "metric", "component", "period_start"]
    assert set(Base.metadata.tables) == ENTITLEMENT_TABLES | {"plans"}


def test_alembic_check_reports_no_difference(migrated: Cluster) -> None:
    result = alembic(migrated, "check")
    assert result.returncode == 0, result.stderr
    assert "No new upgrade operations detected" in result.stdout + result.stderr


def test_model_columns_match_database_columns(migrated: Cluster) -> None:
    for name, table in Base.metadata.tables.items():
        rows = run(
            migrated,
            "SELECT column_name FROM information_schema.columns"
            f" WHERE table_schema = 'public' AND table_name = '{name}'",
        )
        assert set(rows.split()) == {column.name for column in table.columns}, name


def test_limit_reservation_is_unique_per_sub_and_idempotency_key(migrated: Cluster) -> None:
    insert = (
        "INSERT INTO limit_reservations (id, sub, metric, amount, state, idempotency_key)"
        " VALUES (gen_random_uuid(), '{sub}', 'mail.mailboxes', 1, 'held', '{key}')"
    )
    run(migrated, insert.format(sub=SUB, key=KEY))
    assert rejected(migrated, insert.format(sub=SUB, key=KEY))
    assert not rejected(migrated, insert.format(sub=OTHER_SUB, key=KEY))
    run(migrated, "DELETE FROM limit_reservations")


def test_limit_reservation_rejects_non_positive_amount_and_unknown_state(migrated: Cluster) -> None:
    template = (
        "INSERT INTO limit_reservations (id, sub, metric, amount, state, idempotency_key)"
        " VALUES (gen_random_uuid(), '{sub}', 'm', {amount}, '{state}', gen_random_uuid())"
    )
    assert rejected(migrated, template.format(sub=SUB, amount=0, state="held"))
    assert rejected(migrated, template.format(sub=SUB, amount=1, state="unknown"))


def test_usage_counter_key_includes_period_start(migrated: Cluster) -> None:
    insert = (
        "INSERT INTO usage_counters (sub, metric, component, period_start, measured_at,"
        " source_service) VALUES ('{sub}', 'storage.bytes', 'files', '{start}', now(), 'cloud')"
    )
    run(migrated, insert.format(sub=SUB, start="-infinity"))
    assert rejected(migrated, insert.format(sub=SUB, start="-infinity"))
    assert not rejected(migrated, insert.format(sub=SUB, start="2026-10-01 00:00:00+00"))
    run(migrated, "DELETE FROM usage_counters")


def test_org_roles_member_belongs_to_one_organization(migrated: Cluster) -> None:
    insert = "INSERT INTO org_roles (org_id, member_sub, role) VALUES ('{org}', '{sub}', 'member')"
    run(migrated, insert.format(org=KEY, sub=SUB))
    assert rejected(migrated, insert.format(org=OTHER_SUB, sub=SUB))
    run(migrated, "DELETE FROM org_roles")


def test_override_requires_known_feature(migrated: Cluster) -> None:
    statement = (
        "INSERT INTO entitlement_overrides (sub, feature_key, value, reason, set_by)"
        f" VALUES ('{SUB}', 'unknown.feature', '1', 'test', 'operator')"
    )
    assert rejected(migrated, statement)


def test_account_projection_rejects_unknown_kind(migrated: Cluster) -> None:
    statement = (
        "INSERT INTO account_projection (account_sub, kind, status)"
        f" VALUES ('{SUB}', 'guest', 'active')"
    )
    assert rejected(migrated, statement)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
