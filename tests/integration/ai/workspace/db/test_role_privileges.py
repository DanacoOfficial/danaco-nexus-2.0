# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/workspace/db/test_role_privileges.py
# Responsibility:   Implements test_role_privileges.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Uprawnienia ról: aplikacja bez DDL, `audit_log` tylko do dopisywania i oznaczania przekazania."""

from uuid import uuid4

import psycopg
import pytest
from builder_services import Cluster
from psycopg import errors
from workspace_schema import APP, MAINTENANCE, acting_as, as_migrator

ENTRY = str(uuid4())


@pytest.fixture
def audited(schema_database: Cluster) -> Cluster:
    with psycopg.connect(as_migrator(schema_database).conninfo) as connection:
        connection.execute("TRUNCATE workspace.audit_log")
        connection.execute(
            "INSERT INTO workspace.audit_log (id, time, component, action, outcome, actor_type,"
            " subject_sub, request_id, target_type, target_id, prev_hash, entry_hash)"
            " VALUES (%s, now(), 'workspace', 'workspace.deleted', 'success', 'user', 'sub', 'r1',"
            " 'workspace', 'w1', '\\x00', '\\x01')",
            (ENTRY,),
        )
        connection.commit()
    return schema_database


def test_application_appends_and_reads_audit_log(audited: Cluster) -> None:
    with acting_as(audited, APP) as connection:
        connection.execute(
            "INSERT INTO workspace.audit_log (id, time, component, action, outcome, actor_type,"
            " subject_sub, request_id, target_type, target_id, prev_hash, entry_hash)"
            " VALUES (%s, now(), 'workspace', 'member.removed', 'success', 'user', 'sub', 'r2',"
            " 'workspace', 'w1', '\\x01', '\\x02')",
            (str(uuid4()),),
        )
        row = connection.execute("SELECT count(*) FROM workspace.audit_log").fetchone()
    assert row == (2,)


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE workspace.audit_log SET action = 'zmieniona'",
        "UPDATE workspace.audit_log SET subject_sub = 'inny'",
        "UPDATE workspace.audit_log SET entry_hash = '\\x09'",
        "DELETE FROM workspace.audit_log",
        "TRUNCATE workspace.audit_log",
    ],
)
def test_application_cannot_change_or_delete_audit_entries(
    audited: Cluster, statement: str
) -> None:
    with acting_as(audited, APP) as connection, pytest.raises(errors.InsufficientPrivilege):
        connection.execute(statement)


def test_application_marks_entry_as_forwarded(audited: Cluster) -> None:
    with acting_as(audited, APP) as connection:
        updated = connection.execute("UPDATE workspace.audit_log SET forwarded_at = now()")
        assert updated.rowcount == 1


def test_maintenance_pseudonymizes_and_deletes_but_keeps_content(audited: Cluster) -> None:
    with acting_as(audited, MAINTENANCE) as connection:
        updated = connection.execute(
            "UPDATE workspace.audit_log SET subject_sub = 'p:abc', ip_prefix = NULL"
        )
        assert updated.rowcount == 1
        with pytest.raises(errors.InsufficientPrivilege):
            connection.execute("UPDATE workspace.audit_log SET action = 'zmieniona'")
    with acting_as(audited, MAINTENANCE) as connection:
        deleted = connection.execute("DELETE FROM workspace.audit_log")
        assert deleted.rowcount == 1


@pytest.mark.parametrize("role", [APP, MAINTENANCE])
@pytest.mark.parametrize(
    "statement",
    [
        "CREATE TABLE workspace.obca (id int)",
        "CREATE TABLE public.obca (id int)",
        "ALTER TABLE workspace.workspaces ADD COLUMN extra int",
        "DROP TABLE workspace.members",
        "CREATE SCHEMA obcy",
        "TRUNCATE workspace.workspaces",
    ],
)
def test_runtime_roles_have_no_ddl(schema_database: Cluster, role: str, statement: str) -> None:
    with (
        acting_as(schema_database, role) as connection,
        pytest.raises((errors.InsufficientPrivilege, errors.UndefinedTable)),
    ):
        connection.execute(statement)


def test_runtime_roles_work_on_event_and_privacy_tables(schema_database: Cluster) -> None:
    for role in (APP, MAINTENANCE):
        with acting_as(schema_database, role) as connection:
            connection.execute(
                "INSERT INTO workspace.event_outbox (id, stream, envelope)"
                " VALUES (%s, 'nexus:events:workspace', '{}')",
                (str(uuid4()),),
            )
            connection.execute(
                "INSERT INTO workspace.privacy_requests"
                " (id, kind, correlation_id, user_id, status)"
                " VALUES (%s, 'purge', %s, %s, 'running')",
                (str(uuid4()), str(uuid4()), str(uuid4())),
            )
            connection.execute(
                "INSERT INTO workspace.processed_events (group_name, event_id) VALUES ('g', %s)",
                (str(uuid4()),),
            )
            for table in ("event_outbox", "privacy_requests", "processed_events"):
                row = connection.execute(f"SELECT count(*) FROM workspace.{table}").fetchone()
                assert row is not None
                count = row[0]
                assert isinstance(count, int)
                assert count >= 1, (role, table)


def test_security_definer_functions_are_not_executable_by_public(schema_database: Cluster) -> None:
    with psycopg.connect(schema_database.conninfo) as connection:
        connection.execute("CREATE ROLE outsider NOLOGIN")
        try:
            connection.execute("SET LOCAL ROLE outsider")
            connection.execute("SELECT 1")
            with pytest.raises(errors.InsufficientPrivilege):
                connection.execute("SELECT workspace.is_member(gen_random_uuid())")
        finally:
            connection.rollback()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
