# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/ai/workspace/db/test_workspace_schema.py
# Responsibility:   Implements test_workspace_schema.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Ograniczenia tabel schematu workspace; dane zakłada właściciel schematu (poza RLS)."""

from collections.abc import Iterator
from uuid import uuid4

import psycopg
import pytest
from builder_services import Cluster
from psycopg import errors
from workspace_schema import as_migrator

ORG = str(uuid4())


@pytest.fixture
def db(schema_database: Cluster) -> Iterator[psycopg.Connection[tuple[object, ...]]]:
    with psycopg.connect(as_migrator(schema_database).conninfo) as connection:
        yield connection
        connection.rollback()


def workspace(
    db: psycopg.Connection[tuple[object, ...]],
    *,
    kind: str = "project",
    owner: str | None = None,
    org: str | None = None,
    slug: str | None = None,
) -> str:
    identifier = str(uuid4())
    db.execute(
        "INSERT INTO workspace.workspaces (id, kind, org_id, owner_user_id, name, slug)"
        " VALUES (%s, %s, %s, %s, 'Przestrzeń', %s)",
        (identifier, kind, org, owner or str(uuid4()), slug or f"s-{identifier[:8]}"),
    )
    return identifier


def member(
    db: psycopg.Connection[tuple[object, ...]], workspace_id: str, role: str = "viewer"
) -> str:
    user = str(uuid4())
    db.execute(
        "INSERT INTO workspace.members (workspace_id, user_id, role, source)"
        " VALUES (%s, %s, %s, 'invitation')",
        (workspace_id, user, role),
    )
    return user


UNIQUE, CHECK, FOREIGN_KEY = "23505", "23514", "23503"


def rejected(
    db: psycopg.Connection[tuple[object, ...]], statement: str, *args: object
) -> str | None:
    """Wykonuje instrukcję, która ma zostać odrzucona; zwraca kod SQLSTATE błędu."""
    db.execute("SAVEPOINT attempt")
    try:
        db.execute(statement, args)
    except psycopg.Error as error:
        return error.sqlstate
    finally:
        db.execute("ROLLBACK TO SAVEPOINT attempt")
    return None


def test_one_personal_workspace_per_account(db: psycopg.Connection[tuple[object, ...]]) -> None:
    owner = str(uuid4())
    workspace(db, kind="personal", owner=owner)
    db.execute("SAVEPOINT attempt")
    with pytest.raises(errors.UniqueViolation):
        workspace(db, kind="personal", owner=owner)
    db.execute("ROLLBACK TO SAVEPOINT attempt")
    workspace(db, kind="personal")


def test_one_team_workspace_per_organization(db: psycopg.Connection[tuple[object, ...]]) -> None:
    org = str(uuid4())
    workspace(db, kind="team", org=org)
    db.execute("SAVEPOINT attempt")
    with pytest.raises(errors.UniqueViolation):
        workspace(db, kind="team", org=org)
    db.execute("ROLLBACK TO SAVEPOINT attempt")
    workspace(db, kind="project", org=org)


def test_team_workspace_requires_organization(db: psycopg.Connection[tuple[object, ...]]) -> None:
    with pytest.raises(errors.CheckViolation):
        workspace(db, kind="team", org=None)


def test_slug_is_unique_per_organization_or_per_owner(
    db: psycopg.Connection[tuple[object, ...]],
) -> None:
    org, owner = str(uuid4()), str(uuid4())
    workspace(db, org=org, slug="projekt")
    workspace(db, org=str(uuid4()), slug="projekt")
    workspace(db, owner=owner, slug="projekt")
    db.execute("SAVEPOINT attempt")
    with pytest.raises(errors.UniqueViolation):
        workspace(db, org=org, slug="projekt")
    db.execute("ROLLBACK TO SAVEPOINT attempt")
    with pytest.raises(errors.UniqueViolation):
        workspace(db, owner=owner, slug="projekt")


@pytest.mark.parametrize(("column", "value"), [("kind", "company"), ("status", "frozen")])
def test_workspace_enumerations_are_enforced(
    db: psycopg.Connection[tuple[object, ...]], column: str, value: str
) -> None:
    identifier = workspace(db)
    assert (
        rejected(
            db,
            f"UPDATE workspace.workspaces SET {column} = %s WHERE id = %s",
            value,
            identifier,
        )
        == CHECK
    )


def test_exactly_one_owner_per_workspace(db: psycopg.Connection[tuple[object, ...]]) -> None:
    identifier = workspace(db)
    member(db, identifier, "owner")
    member(db, identifier, "admin")
    member(db, identifier, "editor")
    db.execute("SAVEPOINT attempt")
    with pytest.raises(errors.UniqueViolation):
        member(db, identifier, "owner")
    db.execute("ROLLBACK TO SAVEPOINT attempt")
    other = workspace(db)
    member(db, other, "owner")


@pytest.mark.parametrize(("role", "source"), [("guest", "creator"), ("viewer", "import")])
def test_member_role_and_source_are_enforced(
    db: psycopg.Connection[tuple[object, ...]], role: str, source: str
) -> None:
    identifier = workspace(db)
    assert (
        rejected(
            db,
            "INSERT INTO workspace.members (workspace_id, user_id, role, source)"
            " VALUES (%s, %s, %s, %s)",
            identifier,
            str(uuid4()),
            role,
            source,
        )
        == CHECK
    )


def test_member_requires_existing_workspace(db: psycopg.Connection[tuple[object, ...]]) -> None:
    assert (
        rejected(
            db,
            "INSERT INTO workspace.members (workspace_id, user_id, role, source)"
            " VALUES (%s, %s, 'viewer', 'creator')",
            str(uuid4()),
            str(uuid4()),
        )
        == FOREIGN_KEY
    )


def test_deleting_workspace_removes_dependent_rows(
    db: psycopg.Connection[tuple[object, ...]],
) -> None:
    identifier = workspace(db)
    member(db, identifier, "owner")
    invitation(db, identifier)
    project = code_project(db, identifier)
    session(db, project)
    db.execute(
        "INSERT INTO workspace.workspace_resources"
        " (id, workspace_id, service, resource_type, resource_id, title, added_by)"
        " VALUES (%s, %s, 'cloud', 'folder', 'f1', 'Folder', %s)",
        (str(uuid4()), identifier, str(uuid4())),
    )
    db.execute("DELETE FROM workspace.workspaces WHERE id = %s", (identifier,))
    for table in ("members", "invitations", "workspace_resources", "code_projects"):
        count = db.execute(f"SELECT count(*) FROM workspace.{table}").fetchone()
        assert count == (0,), table
    assert db.execute("SELECT count(*) FROM workspace.code_sessions").fetchone() == (0,)


def invitation(
    db: psycopg.Connection[tuple[object, ...]],
    workspace_id: str,
    email: str = "ala@example.pl",
    role: str = "editor",
) -> str:
    identifier = str(uuid4())
    db.execute(
        "INSERT INTO workspace.invitations"
        " (id, token_hash, workspace_id, email, role, invited_by, expires_at)"
        " VALUES (%s, %s, %s, %s, %s, %s, now() + interval '14 days')",
        (identifier, uuid4().hex + uuid4().hex, workspace_id, email, role, str(uuid4())),
    )
    return identifier


def test_pending_invitation_is_unique_per_address(
    db: psycopg.Connection[tuple[object, ...]],
) -> None:
    identifier = workspace(db)
    first = invitation(db, identifier)
    db.execute("SAVEPOINT attempt")
    with pytest.raises(errors.UniqueViolation):
        invitation(db, identifier)
    db.execute("ROLLBACK TO SAVEPOINT attempt")
    db.execute("UPDATE workspace.invitations SET revoked_at = now() WHERE id = %s", (first,))
    invitation(db, identifier)


def test_invitation_constraints(db: psycopg.Connection[tuple[object, ...]]) -> None:
    identifier = workspace(db)
    for email, role in (("Ala@Example.pl", "editor"), ("ala@example.pl", "owner")):
        db.execute("SAVEPOINT attempt")
        with pytest.raises(errors.CheckViolation):
            invitation(db, identifier, email=email, role=role)
        db.execute("ROLLBACK TO SAVEPOINT attempt")
    db.execute("SAVEPOINT attempt")
    with pytest.raises(errors.CheckViolation):
        db.execute(
            "INSERT INTO workspace.invitations"
            " (id, token_hash, workspace_id, email, role, invited_by, expires_at)"
            " VALUES (%s, 'zly', %s, 'a@b.pl', 'viewer', %s, now())",
            (str(uuid4()), identifier, str(uuid4())),
        )
    db.execute("ROLLBACK TO SAVEPOINT attempt")


def test_invitation_token_hash_is_unique(db: psycopg.Connection[tuple[object, ...]]) -> None:
    identifier = workspace(db)
    token_hash = "a" * 64
    statement = (
        "INSERT INTO workspace.invitations"
        " (id, token_hash, workspace_id, email, role, invited_by, expires_at)"
        " VALUES (%s, %s, %s, %s, 'viewer', %s, now())"
    )
    db.execute(statement, (str(uuid4()), token_hash, identifier, "a@b.pl", str(uuid4())))
    assert (
        rejected(db, statement, str(uuid4()), token_hash, identifier, "c@d.pl", str(uuid4()))
        == UNIQUE
    )


def test_resource_is_attached_once_and_service_is_known(
    db: psycopg.Connection[tuple[object, ...]],
) -> None:
    identifier = workspace(db)
    statement = (
        "INSERT INTO workspace.workspace_resources"
        " (id, workspace_id, service, resource_type, resource_id, title, added_by)"
        " VALUES (%s, %s, %s, 'folder', 'f1', 'Folder', %s)"
    )
    db.execute(statement, (str(uuid4()), identifier, "cloud", str(uuid4())))
    assert rejected(db, statement, str(uuid4()), identifier, "cloud", str(uuid4())) == UNIQUE
    assert rejected(db, statement, str(uuid4()), identifier, "billing", str(uuid4())) == CHECK


def code_project(
    db: psycopg.Connection[tuple[object, ...]], workspace_id: str, name: str = "serwis"
) -> str:
    identifier = str(uuid4())
    db.execute(
        "INSERT INTO workspace.code_projects (id, workspace_id, name, created_by)"
        " VALUES (%s, %s, %s, %s)",
        (identifier, workspace_id, name, str(uuid4())),
    )
    return identifier


def session(
    db: psycopg.Connection[tuple[object, ...]],
    project_id: str,
    mode: str = "shared",
    path: str | None = None,
    active_run: str | None = None,
) -> str:
    identifier = str(uuid4())
    db.execute(
        "INSERT INTO workspace.code_sessions (id, code_project_id, conversation_id, mode, branch,"
        " base_branch, worktree_path, active_run_id, created_by)"
        " VALUES (%s, %s, %s, %s, 'main', 'main', %s, %s, %s)",
        (identifier, project_id, str(uuid4()), mode, path, active_run, str(uuid4())),
    )
    return identifier


def test_code_project_name_is_unique_among_active_projects(
    db: psycopg.Connection[tuple[object, ...]],
) -> None:
    identifier = workspace(db)
    first = code_project(db, identifier)
    db.execute("SAVEPOINT attempt")
    with pytest.raises(errors.UniqueViolation):
        code_project(db, identifier)
    db.execute("ROLLBACK TO SAVEPOINT attempt")
    db.execute("UPDATE workspace.code_projects SET deleted_at = now() WHERE id = %s", (first,))
    code_project(db, identifier)
    code_project(db, workspace(db))


@pytest.mark.parametrize("name", ["", ".ukryty", "ze spacją", "a" * 65, "ś"])
def test_code_project_name_follows_project_name_pattern(
    db: psycopg.Connection[tuple[object, ...]], name: str
) -> None:
    identifier = workspace(db)
    with pytest.raises((errors.CheckViolation, errors.StringDataRightTruncation)):
        code_project(db, identifier, name)


def test_code_project_defaults_and_size(db: psycopg.Connection[tuple[object, ...]]) -> None:
    project = code_project(db, workspace(db))
    row = db.execute(
        "SELECT status, default_branch, size_bytes FROM workspace.code_projects WHERE id = %s",
        (project,),
    ).fetchone()
    assert row == ("creating", "main", 0)
    assert (
        rejected(
            db,
            "UPDATE workspace.code_projects SET size_bytes = -1 WHERE id = %s",
            project,
        )
        == CHECK
    )
    assert (
        rejected(
            db,
            "UPDATE workspace.code_projects SET status = 'gone' WHERE id = %s",
            project,
        )
        == CHECK
    )


def test_session_modes_and_worktree_path(db: psycopg.Connection[tuple[object, ...]]) -> None:
    project = code_project(db, workspace(db))
    session(db, project, "worktree", ".nexus-sesje/abc")
    for mode, path in (
        ("worktree", None),
        ("shared", ".nexus-sesje/abc"),
        ("worktree", "../poza"),
        ("worktree", ".nexus-sesje/a/b"),
        ("detached", None),
    ):
        db.execute("SAVEPOINT attempt")
        with pytest.raises(errors.CheckViolation):
            session(db, project, mode, path)
        db.execute("ROLLBACK TO SAVEPOINT attempt")


def test_one_active_run_per_shared_tree(db: psycopg.Connection[tuple[object, ...]]) -> None:
    project = code_project(db, workspace(db))
    session(db, project, active_run=str(uuid4()))
    session(db, project)
    session(db, project, "worktree", ".nexus-sesje/a", active_run=str(uuid4()))
    db.execute("SAVEPOINT attempt")
    with pytest.raises(errors.UniqueViolation):
        session(db, project, active_run=str(uuid4()))
    db.execute("ROLLBACK TO SAVEPOINT attempt")


def test_conversation_belongs_to_one_session(db: psycopg.Connection[tuple[object, ...]]) -> None:
    project = code_project(db, workspace(db))
    conversation = str(uuid4())
    statement = (
        "INSERT INTO workspace.code_sessions (id, code_project_id, conversation_id, mode, branch,"
        " base_branch, created_by) VALUES (%s, %s, %s, 'shared', 'b', 'main', %s)"
    )
    db.execute(statement, (str(uuid4()), project, conversation, str(uuid4())))
    assert rejected(db, statement, str(uuid4()), project, conversation, str(uuid4())) == UNIQUE


def audit_row(
    db: psycopg.Connection[tuple[object, ...]],
    component: str = "workspace",
    outcome: str = "success",
) -> None:
    db.execute(
        "INSERT INTO workspace.audit_log (id, time, component, action, outcome, actor_type,"
        " subject_sub, request_id, target_type, target_id, prev_hash, entry_hash)"
        " VALUES (%s, now(), %s, 'workspace.deleted', %s, 'user', %s, 'r1', 'workspace', 'w1',"
        " '\\x00', '\\x01')",
        (str(uuid4()), component, outcome, str(uuid4())),
    )


def test_audit_log_accepts_valid_entry_and_rejects_wrong_values(
    db: psycopg.Connection[tuple[object, ...]],
) -> None:
    audit_row(db)
    for component, outcome in (("builder", "success"), ("workspace", "unknown")):
        db.execute("SAVEPOINT attempt")
        with pytest.raises(errors.CheckViolation):
            audit_row(db, component, outcome)
        db.execute("ROLLBACK TO SAVEPOINT attempt")


def test_privacy_request_is_idempotent_per_correlation(
    db: psycopg.Connection[tuple[object, ...]],
) -> None:
    correlation = str(uuid4())
    statement = (
        "INSERT INTO workspace.privacy_requests (id, kind, correlation_id, user_id, status)"
        " VALUES (%s, %s, %s, %s, %s)"
    )
    db.execute(statement, (str(uuid4()), "purge", correlation, str(uuid4()), "running"))
    db.execute(statement, (str(uuid4()), "export", correlation, str(uuid4()), "running"))
    assert (
        rejected(db, statement, str(uuid4()), "purge", correlation, str(uuid4()), "done") == UNIQUE
    )
    assert (
        rejected(db, statement, str(uuid4()), "purge", str(uuid4()), str(uuid4()), "completed")
        == CHECK
    )


def test_event_tables_defaults_and_keys(db: psycopg.Connection[tuple[object, ...]]) -> None:
    event = str(uuid4())
    db.execute(
        "INSERT INTO workspace.event_outbox (id, stream, envelope)"
        " VALUES (%s, 'nexus:events:workspace', '{}')",
        (event,),
    )
    row = db.execute(
        "SELECT attempts, published_at FROM workspace.event_outbox WHERE id = %s", (event,)
    ).fetchone()
    assert row == (0, None)
    assert (
        rejected(
            db,
            "UPDATE workspace.event_outbox SET attempts = -1 WHERE id = %s",
            event,
        )
        == CHECK
    )
    statement = "INSERT INTO workspace.processed_events (group_name, event_id) VALUES ('g', %s)"
    db.execute(statement, (event,))
    assert rejected(db, statement, event) == UNIQUE

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
