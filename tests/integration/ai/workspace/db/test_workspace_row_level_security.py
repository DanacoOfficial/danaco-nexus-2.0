# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/workspace/db/test_workspace_row_level_security.py
# Responsibility:   Implements test_workspace_row_level_security.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Izolacja wierszy: rola aplikacji widzi i zmienia tylko przestrzenie, których jest członkiem."""

from collections.abc import Iterator
from hashlib import sha256
from uuid import UUID, uuid4

import psycopg
import pytest
from builder_services import Cluster
from psycopg import errors
from workspace_schema import APP, MAINTENANCE, acting_as, as_migrator

RLS_TABLES = (
    "workspaces",
    "members",
    "invitations",
    "workspace_resources",
    "code_projects",
    "code_sessions",
)
ALICE, BOB, CAROL = (str(uuid4()) for _ in range(3))


@pytest.fixture
def data(schema_database: Cluster) -> Iterator[Cluster]:
    """Fixture tworzy dwie przestrzenie: Alicja i Bob należą do pierwszej, Karol sam do drugiej."""
    owner = as_migrator(schema_database)
    with psycopg.connect(owner.conninfo) as connection:
        connection.execute("TRUNCATE workspace.workspaces CASCADE")
        connection.execute(
            "INSERT INTO workspace.workspaces (id, kind, owner_user_id, name, slug)"
            " VALUES ('11111111-0000-0000-0000-000000000001', 'project', %s, 'Wspólna', 'wspolna')",
            (ALICE,),
        )
        connection.execute(
            "INSERT INTO workspace.workspaces (id, kind, owner_user_id, name, slug)"
            " VALUES ('22222222-0000-0000-0000-000000000002', 'project', %s, 'Karola', 'karola')",
            (CAROL,),
        )
        for workspace_id, user, role in (
            ("11111111-0000-0000-0000-000000000001", ALICE, "owner"),
            ("11111111-0000-0000-0000-000000000001", BOB, "viewer"),
            ("22222222-0000-0000-0000-000000000002", CAROL, "owner"),
        ):
            connection.execute(
                "INSERT INTO workspace.members (workspace_id, user_id, role, source)"
                " VALUES (%s, %s, %s, 'creator')",
                (workspace_id, user, role),
            )
        for workspace_id in (
            "11111111-0000-0000-0000-000000000001",
            "22222222-0000-0000-0000-000000000002",
        ):
            seed_dependents(connection, workspace_id)
        connection.commit()
    yield schema_database


def seed_dependents(connection: psycopg.Connection[tuple[object, ...]], workspace_id: str) -> None:
    project = str(uuid4())
    connection.execute(
        "INSERT INTO workspace.invitations"
        " (id, token_hash, workspace_id, email, role, invited_by, expires_at)"
        " VALUES (%s, %s, %s, 'dorota@example.pl', 'viewer', %s, now() + interval '1 day')",
        (str(uuid4()), sha256(workspace_id.encode()).hexdigest(), workspace_id, ALICE),
    )
    connection.execute(
        "INSERT INTO workspace.workspace_resources"
        " (id, workspace_id, service, resource_type, resource_id, title, added_by)"
        " VALUES (%s, %s, 'cloud', 'folder', 'f1', 'Folder', %s)",
        (str(uuid4()), workspace_id, ALICE),
    )
    connection.execute(
        "INSERT INTO workspace.code_projects (id, workspace_id, name, created_by)"
        " VALUES (%s, %s, 'serwis', %s)",
        (project, workspace_id, ALICE),
    )
    connection.execute(
        "INSERT INTO workspace.code_sessions (id, code_project_id, conversation_id, mode, branch,"
        " base_branch, created_by) VALUES (%s, %s, %s, 'shared', 'b', 'main', %s)",
        (str(uuid4()), project, str(uuid4()), ALICE),
    )


def count(connection: psycopg.Connection[tuple[object, ...]], table: str) -> int:
    row = connection.execute(f"SELECT count(*) FROM workspace.{table}").fetchone()
    assert row is not None
    return int(str(row[0]))


@pytest.mark.parametrize("table", RLS_TABLES)
def test_query_without_subject_returns_no_rows(data: Cluster, table: str) -> None:
    with acting_as(data, APP) as connection:
        assert count(connection, table) == 0


@pytest.mark.parametrize("table", RLS_TABLES)
def test_empty_subject_returns_no_rows(data: Cluster, table: str) -> None:
    with acting_as(data, APP, "") as connection:
        assert count(connection, table) == 0


@pytest.mark.parametrize("table", RLS_TABLES)
def test_stranger_sees_nothing(data: Cluster, table: str) -> None:
    with acting_as(data, APP, str(uuid4())) as connection:
        assert count(connection, table) == 0


@pytest.mark.parametrize("table", RLS_TABLES)
def test_member_sees_only_own_workspace_rows(data: Cluster, table: str) -> None:
    with acting_as(data, APP, CAROL) as connection:
        assert count(connection, table) == 1
    with acting_as(data, APP, BOB) as connection:
        assert count(connection, table) == (2 if table == "members" else 1)


def test_member_cannot_touch_foreign_workspace(data: Cluster) -> None:
    with acting_as(data, APP, CAROL) as connection:
        updated = connection.execute("UPDATE workspace.workspaces SET name = 'x'")
        assert updated.rowcount == 1
        deleted = connection.execute(
            "DELETE FROM workspace.code_projects WHERE workspace_id = %s",
            ("11111111-0000-0000-0000-000000000001",),
        )
        assert deleted.rowcount == 0


def test_insert_into_foreign_workspace_is_rejected(data: Cluster) -> None:
    with acting_as(data, APP, CAROL) as connection, pytest.raises(errors.InsufficientPrivilege):
        connection.execute(
            "INSERT INTO workspace.code_projects (id, workspace_id, name, created_by)"
            " VALUES (%s, '11111111-0000-0000-0000-000000000001', 'obcy', %s)",
            (str(uuid4()), CAROL),
        )


def test_member_cannot_add_himself_to_foreign_workspace(data: Cluster) -> None:
    with acting_as(data, APP, CAROL) as connection, pytest.raises(errors.InsufficientPrivilege):
        connection.execute(
            "INSERT INTO workspace.members (workspace_id, user_id, role, source)"
            " VALUES ('11111111-0000-0000-0000-000000000001', %s, 'owner', 'creator')",
            (CAROL,),
        )


def test_creator_can_open_workspace_and_become_its_owner(data: Cluster) -> None:
    user, identifier = str(uuid4()), str(uuid4())
    with acting_as(data, APP, user) as connection:
        created = connection.execute(
            "INSERT INTO workspace.workspaces (id, kind, owner_user_id, name, slug)"
            " VALUES (%s, 'personal', %s, 'Moja', 'moja') RETURNING id",
            (identifier, user),
        ).fetchone()
        assert created == (UUID(identifier),)
        connection.execute(
            "INSERT INTO workspace.members (workspace_id, user_id, role, source)"
            " VALUES (%s, %s, 'owner', 'creator')",
            (identifier, user),
        )
        assert count(connection, "members") == 1


def test_nobody_creates_workspace_owned_by_someone_else(data: Cluster) -> None:
    with acting_as(data, APP, CAROL) as connection, pytest.raises(errors.InsufficientPrivilege):
        connection.execute(
            "INSERT INTO workspace.workspaces (id, kind, owner_user_id, name, slug)"
            " VALUES (%s, 'project', %s, 'Podszyta', 'podszyta')",
            (str(uuid4()), ALICE),
        )


def test_removed_member_loses_access(data: Cluster) -> None:
    with acting_as(data, APP, ALICE) as connection:
        connection.execute("DELETE FROM workspace.members WHERE user_id = %s", (BOB,))
    with acting_as(data, APP, BOB) as connection:
        assert count(connection, "workspaces") == 1
    with psycopg.connect(as_migrator(data).conninfo) as connection:
        connection.execute("DELETE FROM workspace.members WHERE user_id = %s", (BOB,))
        connection.commit()
    with acting_as(data, APP, BOB) as connection:
        assert count(connection, "workspaces") == 0


def test_maintenance_role_sees_all_rows(data: Cluster) -> None:
    with acting_as(data, MAINTENANCE) as connection:
        assert count(connection, "workspaces") == 2
        assert count(connection, "code_sessions") == 2


def test_application_role_has_no_bypass_and_no_ownership(data: Cluster) -> None:
    with psycopg.connect(data.conninfo) as connection:
        bypass = connection.execute(
            "SELECT rolbypassrls OR rolsuper FROM pg_roles WHERE rolname = %s", (APP,)
        ).fetchone()
        owned = connection.execute(
            "SELECT count(*) FROM pg_tables WHERE schemaname = 'workspace' AND tableowner = %s",
            (APP,),
        ).fetchone()
    assert bypass == (False,)
    assert owned == (0,)


def test_invitation_preview_requires_matching_address(data: Cluster) -> None:
    token_hash = sha256(b"11111111-0000-0000-0000-000000000001").hexdigest()
    with acting_as(data, APP, str(uuid4())) as connection:
        found = connection.execute(
            "SELECT workspace_name, role FROM workspace.preview_invitation(%s, %s)",
            (token_hash, "Dorota@Example.pl"),
        ).fetchall()
        other = connection.execute(
            "SELECT * FROM workspace.preview_invitation(%s, %s)", (token_hash, "ktos@example.pl")
        ).fetchall()
        unknown = connection.execute(
            "SELECT * FROM workspace.preview_invitation(%s, %s)", ("0" * 64, "dorota@example.pl")
        ).fetchall()
    assert found == [("Wspólna", "viewer")]
    assert other == [] == unknown


def test_invitee_claims_invitation_and_joins_once(data: Cluster) -> None:
    token_hash = sha256(b"11111111-0000-0000-0000-000000000001").hexdigest()
    invitee = str(uuid4())
    with acting_as(data, APP, invitee) as connection:
        claimed = connection.execute(
            "SELECT workspace_id, role FROM workspace.claim_invitation(%s, %s)",
            (token_hash, "dorota@example.pl"),
        ).fetchall()
        assert [(str(row[0]), row[1]) for row in claimed] == [
            ("11111111-0000-0000-0000-000000000001", "viewer")
        ]
        connection.execute(
            "INSERT INTO workspace.members (workspace_id, user_id, role, source, added_by)"
            " VALUES ('11111111-0000-0000-0000-000000000001', %s, 'viewer', 'invitation', %s)",
            (invitee, ALICE),
        )
        assert count(connection, "workspaces") == 1
        again = connection.execute(
            "SELECT * FROM workspace.claim_invitation(%s, %s)", (token_hash, "dorota@example.pl")
        ).fetchall()
        assert again == []


def test_claim_does_not_allow_a_higher_role_than_invited(data: Cluster) -> None:
    token_hash = sha256(b"11111111-0000-0000-0000-000000000001").hexdigest()
    invitee = str(uuid4())
    with acting_as(data, APP, invitee) as connection:
        connection.execute(
            "SELECT * FROM workspace.claim_invitation(%s, %s)", (token_hash, "dorota@example.pl")
        )
        with pytest.raises(errors.InsufficientPrivilege):
            connection.execute(
                "INSERT INTO workspace.members (workspace_id, user_id, role, source)"
                " VALUES ('11111111-0000-0000-0000-000000000001', %s, 'admin', 'invitation')",
                (invitee,),
            )


def test_claimed_invitation_cannot_be_reused_in_a_later_transaction(data: Cluster) -> None:
    token_hash = sha256(b"11111111-0000-0000-0000-000000000001").hexdigest()
    invitee = str(uuid4())
    with psycopg.connect(data.conninfo) as connection:
        connection.execute(f"SET LOCAL ROLE {APP}")
        connection.execute("SELECT set_config('app.sub', %s, true)", (invitee,))
        connection.execute(
            "SELECT * FROM workspace.claim_invitation(%s, %s)", (token_hash, "dorota@example.pl")
        )
        connection.commit()
        connection.execute(f"SET LOCAL ROLE {APP}")
        connection.execute("SELECT set_config('app.sub', %s, true)", (invitee,))
        with pytest.raises(errors.InsufficientPrivilege):
            connection.execute(
                "INSERT INTO workspace.members (workspace_id, user_id, role, source)"
                " VALUES ('11111111-0000-0000-0000-000000000001', %s, 'viewer', 'invitation')",
                (invitee,),
            )


def test_expired_or_revoked_invitation_is_not_claimable(data: Cluster) -> None:
    token_hash = sha256(b"11111111-0000-0000-0000-000000000001").hexdigest()
    with psycopg.connect(as_migrator(data).conninfo) as connection:
        connection.execute(
            "UPDATE workspace.invitations SET expires_at = now() - interval '1 second'"
            " WHERE token_hash = %s",
            (token_hash,),
        )
        connection.commit()
    with acting_as(data, APP, str(uuid4())) as connection:
        assert not connection.execute(
            "SELECT * FROM workspace.claim_invitation(%s, %s)", (token_hash, "dorota@example.pl")
        ).fetchall()
        assert not connection.execute(
            "SELECT * FROM workspace.preview_invitation(%s, %s)", (token_hash, "dorota@example.pl")
        ).fetchall()

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
