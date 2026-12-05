# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/platform/test_database_sql.py
# Responsibility:   Implements test_database_sql.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zakładanie baz i ról składnika na prawdziwym klastrze próbnym: odmowy `pg_hba` i prawa DML/DDL."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import replace

import pytest
from platform_server.database_clusters import CLUSTERS, cluster_databases
from platform_server.database_psql import Connection, PsqlError, run_sql
from platform_server.database_sql import create_component_database
from platform_server.registry import wczytaj_rejestr
from sandbox_cluster import AVAILABLE, sandbox_cluster

pytestmark = pytest.mark.skipif(not AVAILABLE, reason="brak programów PostgreSQL 18")

REGISTRY = wczytaj_rejestr()
DATABASES = {
    (b.component, b.environment, b.database): b
    for b in cluster_databases(REGISTRY, CLUSTERS["przedsionki"])
}
HOME_TEST = DATABASES["home", "test", "nexus_home_test"]
HOME_STAGING = DATABASES["home", "przedsionek", "nexus_home_przedsionek"]
CLOUD_NEXTCLOUD = DATABASES["cloud", "test", "nexus_cloud_nextcloud_test"]


@pytest.fixture(scope="module")
def admin() -> Iterator[Connection]:
    with sandbox_cluster(CLUSTERS["przedsionki"]) as connection:
        for database in (HOME_TEST, HOME_STAGING, CLOUD_NEXTCLOUD):
            create_component_database(connection, database)
        yield connection


def _as_role(admin: Connection, role: str) -> Connection:
    return replace(admin, role=role)


def test_role_outside_pair_gets_no_pg_hba_entry(admin: Connection) -> None:
    with pytest.raises(PsqlError, match="no pg_hba.conf entry"):
        run_sql(_as_role(admin, "nexus_home_przedsionek_app"), "SELECT 1", "nexus_home_test")
    with pytest.raises(PsqlError, match="no pg_hba.conf entry"):
        run_sql(_as_role(admin, "nexus_home_test_app"), "SELECT 1", "nexus_home_przedsionek")


def test_app_role_connects_to_own_database(admin: Connection) -> None:
    result = run_sql(
        _as_role(admin, "nexus_home_test_app"), "SELECT current_user", "nexus_home_test"
    )
    assert result == ["nexus_home_test_app"]


def test_app_role_cannot_create_objects_migrator_can(admin: Connection) -> None:
    app = _as_role(admin, "nexus_home_test_app")
    migrations = _as_role(admin, "nexus_home_test_migrator")
    with pytest.raises(PsqlError, match="permission denied"):
        run_sql(app, "CREATE TABLE app.proba (id int)", "nexus_home_test")
    run_sql(migrations, "CREATE TABLE app.proba (id serial PRIMARY KEY)", "nexus_home_test")
    run_sql(app, "INSERT INTO app.proba DEFAULT VALUES", "nexus_home_test")
    assert run_sql(app, "SELECT count(*) FROM proba", "nexus_home_test") == ["1"]
    with pytest.raises(PsqlError, match="must be owner"):
        run_sql(app, "DROP TABLE app.proba", "nexus_home_test")


def test_public_schema_is_closed_for_app_role(admin: Connection) -> None:
    with pytest.raises(PsqlError, match="permission denied"):
        run_sql(
            _as_role(admin, "nexus_home_test_app"),
            "CREATE TABLE public.x (a int)",
            "nexus_home_test",
        )


def test_roles_have_no_administrative_privileges(admin: Connection) -> None:
    result = run_sql(
        admin,
        "SELECT rolname FROM pg_roles WHERE rolname LIKE 'nexus\\_%' AND "
        "(rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)",
    )
    assert result == []


def test_extra_database_is_owned_by_app_role(admin: Connection) -> None:
    owner = run_sql(
        admin,
        "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname='nexus_cloud_nextcloud_test'",
    )
    assert owner == ["nexus_cloud_nextcloud_test_app"]
    app = _as_role(admin, "nexus_cloud_nextcloud_test_app")
    assert run_sql(app, "SELECT 1", "nexus_cloud_nextcloud_test") == ["1"]


def test_repeated_creation_is_idempotent(admin: Connection) -> None:
    create_component_database(admin, HOME_TEST)
    assert run_sql(_as_role(admin, "nexus_home_test_app"), "SELECT 1", "nexus_home_test") == ["1"]


def test_public_connect_privilege_is_revoked(admin: Connection) -> None:
    privileges = run_sql(
        admin, "SELECT datacl::text FROM pg_database WHERE datname = 'nexus_home_test'"
    )
    entries = privileges[0].strip("{}").split(",")
    assert not any(entry.startswith("=") for entry in entries), entries


def test_disallowed_name_is_rejected(admin: Connection) -> None:
    from platform_server.errors import BladBlokady

    invalid = replace(HOME_TEST, app_role='x"; DROP DATABASE postgres; --')
    with pytest.raises(BladBlokady, match="niedozwolona nazwa"):
        create_component_database(admin, invalid)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
