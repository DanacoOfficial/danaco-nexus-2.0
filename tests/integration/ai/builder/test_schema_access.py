# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/builder/test_schema_access.py
# Responsibility:   Implements test_schema_access.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Izolacja i uprawnienia ról schematu builder: RLS, audit_log tylko do dopisywania."""

import uuid

import psycopg
import pytest
from builder_schema import acting_as
from builder_services import Cluster
from psycopg import errors

FIRST = str(uuid.uuid4())
SECOND = str(uuid.uuid4())
OWNER_TABLES = (
    "sites", "blobs", "site_files", "site_version_files", "deployments", "builds", "domains",
    "app_instances", "usage_reports", "workspace_links", "privacy_requests",
)  # fmt: skip


@pytest.fixture(scope="module")
def two_accounts(schema_database: Cluster) -> Cluster:
    with psycopg.connect(schema_database.conninfo, autocommit=True) as connection:
        for user, address in ((FIRST, "pierwsza"), (SECOND, "druga")):
            connection.execute(
                "INSERT INTO builder.sites (user_id, address, title, kind) "
                "VALUES (%s, %s, 'Strona', 'site_static')",
                (user, address),
            )
            connection.execute(
                "INSERT INTO builder.privacy_requests (id, kind, user_id, status) "
                "VALUES (gen_random_uuid(), 'export', %s, 'running')",
                (user,),
            )
    return schema_database


def _count(connection: psycopg.Connection[tuple[object, ...]], table: str) -> object:
    row = connection.execute(f"SELECT count(*) FROM builder.{table}").fetchone()
    return None if row is None else row[0]


def test_query_without_subject_returns_no_rows(two_accounts: Cluster) -> None:
    with acting_as(two_accounts, "builder_app") as connection:
        assert _count(connection, "sites") == 0
        assert _count(connection, "privacy_requests") == 0


def test_query_with_empty_subject_returns_no_rows(two_accounts: Cluster) -> None:
    with acting_as(two_accounts, "builder_app", "") as connection:
        assert _count(connection, "sites") == 0


def test_subject_sees_only_own_rows(two_accounts: Cluster) -> None:
    with acting_as(two_accounts, "builder_app", FIRST) as connection:
        rows = connection.execute("SELECT address FROM builder.sites").fetchall()
    assert rows == [("pierwsza",)]


def test_subject_cannot_write_rows_of_other_account(two_accounts: Cluster) -> None:
    with (
        acting_as(two_accounts, "builder_app", FIRST) as connection,
        pytest.raises(errors.InsufficientPrivilege),
    ):
        connection.execute(
            "INSERT INTO builder.sites (user_id, address, title, kind) "
            "VALUES (%s, 'cudza', 'Strona', 'site_static')",
            (SECOND,),
        )


def test_child_tables_follow_parent_visibility(two_accounts: Cluster) -> None:
    with psycopg.connect(two_accounts.conninfo, autocommit=True) as connection:
        connection.execute(
            "INSERT INTO builder.site_versions"
            " (site_id, number, created_by, file_count, total_size)"
            " SELECT id, 1, 'user', 0, 0 FROM builder.sites"
        )
    with acting_as(two_accounts, "builder_app") as connection:
        assert _count(connection, "site_versions") == 0
    with acting_as(two_accounts, "builder_app", SECOND) as connection:
        assert _count(connection, "site_versions") == 1


def test_every_table_with_user_id_has_row_level_security(schema_database: Cluster) -> None:
    query = (
        "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace "
        "JOIN pg_attribute a ON a.attrelid = c.oid AND a.attname = 'user_id' "
        "WHERE n.nspname = 'builder' AND c.relkind = 'r' AND NOT c.relrowsecurity"
    )
    with psycopg.connect(schema_database.conninfo) as connection:
        assert connection.execute(query).fetchall() == []


def test_owner_tables_listed_in_test_match_schema(schema_database: Cluster) -> None:
    query = (
        "SELECT table_name FROM information_schema.columns "
        "WHERE table_schema = 'builder' AND column_name = 'user_id'"
    )
    with psycopg.connect(schema_database.conninfo) as connection:
        found = {row[0] for row in connection.execute(query)}
    assert found == set(OWNER_TABLES)


@pytest.mark.parametrize("privilege", ["UPDATE", "DELETE", "TRUNCATE"])
def test_application_role_cannot_change_audit_log(schema_database: Cluster, privilege: str) -> None:
    query = "SELECT has_table_privilege('builder_app', 'builder.audit_log', %s)"
    with psycopg.connect(schema_database.conninfo) as connection:
        assert connection.execute(query, (privilege,)).fetchone() == (False,)


@pytest.mark.parametrize("privilege", ["INSERT", "SELECT"])
def test_application_role_can_append_and_read_audit_log(
    schema_database: Cluster, privilege: str
) -> None:
    query = "SELECT has_table_privilege('builder_app', 'builder.audit_log', %s)"
    with psycopg.connect(schema_database.conninfo) as connection:
        assert connection.execute(query, (privilege,)).fetchone() == (True,)


def test_application_role_updates_only_forwarding_mark_of_audit_log(
    schema_database: Cluster,
) -> None:
    with acting_as(schema_database, "builder_app", FIRST) as connection:
        connection.execute(
            "INSERT INTO builder.audit_log (id, time, component, action, outcome, actor_type,"
            " prev_hash, entry_hash) VALUES (gen_random_uuid(), now(), 'builder', 'site.published',"
            " 'success', 'user', '\\x00', '\\x01')"
        )
        connection.execute("UPDATE builder.audit_log SET forwarded_at = now()")
        with pytest.raises(errors.InsufficientPrivilege):
            connection.execute("UPDATE builder.audit_log SET action = 'site.deleted'")


def test_maintenance_role_prunes_audit_log_and_bypasses_row_level_security(
    two_accounts: Cluster,
) -> None:
    with acting_as(two_accounts, "nexus_builder_maintenance") as connection:
        assert _count(connection, "sites") == 2
        connection.execute("DELETE FROM builder.audit_log")


def test_hosting_role_reads_only_public_serving_tables(two_accounts: Cluster) -> None:
    with acting_as(two_accounts, "builder_hosting") as connection:
        assert _count(connection, "sites") == 2
        with pytest.raises(errors.InsufficientPrivilege):
            _count(connection, "blobs")


def test_hosting_role_cannot_write(two_accounts: Cluster) -> None:
    with (
        acting_as(two_accounts, "builder_hosting") as connection,
        pytest.raises(errors.InsufficientPrivilege),
    ):
        connection.execute("DELETE FROM builder.sites")


def test_helper_role_sees_instances_but_not_sites(two_accounts: Cluster) -> None:
    with acting_as(two_accounts, "builder_helper") as connection:
        assert _count(connection, "app_instances") == 0
        with pytest.raises(errors.InsufficientPrivilege):
            _count(connection, "sites")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
