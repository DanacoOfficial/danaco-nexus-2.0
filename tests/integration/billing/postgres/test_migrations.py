# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/billing/postgres/test_migrations.py
# Responsibility:   Implements test_migrations.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Migracje Alembic i uprawnienia ról na PostgreSQL 18."""

import pytest
from postgres_cluster import (
    APP_ROLE,
    DATABASE,
    MIGRATOR_ROLE,
    ROLES_SQL,
    Cluster,
    alembic,
    upgrade_head,
)

pytestmark = pytest.mark.postgres


def test_upgrade_on_empty_database_succeeds(cluster: Cluster) -> None:
    result = upgrade_head(cluster)
    assert result.returncode == 0, result.stderr
    tables = cluster.psql(
        "-c", "SELECT tablename FROM pg_tables WHERE schemaname='public'", database=DATABASE
    )
    assert "idempotency_requests" in tables.split()


def test_upgrade_is_repeatable(cluster: Cluster) -> None:
    assert upgrade_head(cluster).returncode == 0
    assert upgrade_head(cluster).returncode == 0


def test_alembic_has_single_head_and_database_is_on_it(migrated: Cluster) -> None:
    heads = alembic(migrated, "heads").stdout.splitlines()
    assert len(heads) == 1
    assert alembic(migrated, "current").stdout.split()[0] == heads[0].split()[0]


@pytest.mark.parametrize("role", [APP_ROLE, MIGRATOR_ROLE])
def test_role_has_no_superuser_or_createdb(cluster: Cluster, role: str) -> None:
    flags = cluster.psql(
        "-c", f"SELECT rolsuper, rolcreatedb, rolcreaterole FROM pg_roles WHERE rolname = '{role}'"
    ).strip()
    assert flags == "f|f|f"


def test_roles_script_is_repeatable(cluster: Cluster) -> None:
    cluster.psql(
        "-v", f"database={DATABASE}", "-v", f"app_role={APP_ROLE}",
        "-v", f"migrator_role={MIGRATOR_ROLE}", "-f", str(ROLES_SQL),
    )  # fmt: skip


def test_app_role_has_dml_but_no_ddl(migrated: Cluster) -> None:
    row = "('c','GET /x','00000000-0000-0000-0000-000000000001','h','done')"
    cluster = migrated
    cluster.psql(
        "-c", f"INSERT INTO idempotency_requests (caller, method_path, key, request_hash, status) VALUES {row}",
        database=DATABASE, role=APP_ROLE,
    )  # fmt: skip
    cluster.psql("-c", "DELETE FROM idempotency_requests", database=DATABASE, role=APP_ROLE)
    with pytest.raises(Exception, match="permission denied|exit status"):
        cluster.psql("-c", "CREATE TABLE intruder (id int)", database=DATABASE, role=APP_ROLE)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
