# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Izolacja wierszy (RLS) po członkostwie i uprawnienia ról schematu workspace.

Role (nexus_workspace_app, nexus_workspace_maintenance) zakłada platforma; migracja tylko
nadaje im uprawnienia. Funkcje SECURITY DEFINER należą do migratora, który jako właściciel
tabel nie podlega RLS; dzięki temu polityka tabeli members nie wywołuje samej siebie.

Revision ID: 0004
Revises: 0003
"""

from alembic import op
from sqlalchemy.engine import Connection

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

APP = "nexus_workspace_app"
MAINTENANCE = "nexus_workspace_maintenance"
ROLES = (APP, MAINTENANCE)

FUNCTIONS = (
    "workspace.is_member(uuid)",
    "workspace.is_workspace_creator(uuid)",
    "workspace.holds_claimed_invitation(uuid, text)",
    "workspace.preview_invitation(text, text)",
    "workspace.claim_invitation(text, text)",
)

CREATE_FUNCTIONS = """
CREATE FUNCTION workspace.current_subject() RETURNS uuid
LANGUAGE sql STABLE AS $function$
  SELECT nullif(current_setting('app.sub', true), '')::uuid
$function$;

CREATE FUNCTION workspace.is_member(p_workspace_id uuid) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, workspace AS $function$
  SELECT EXISTS (
    SELECT 1 FROM workspace.members m
    WHERE m.workspace_id = p_workspace_id AND m.user_id = workspace.current_subject()
  )
$function$;

CREATE FUNCTION workspace.is_workspace_creator(p_workspace_id uuid) RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, workspace AS $function$
  SELECT EXISTS (
    SELECT 1 FROM workspace.workspaces w
    WHERE w.id = p_workspace_id AND w.owner_user_id = workspace.current_subject()
  )
$function$;

CREATE FUNCTION workspace.holds_claimed_invitation(p_workspace_id uuid, p_role text)
RETURNS boolean
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, workspace AS $function$
  SELECT EXISTS (
    SELECT 1 FROM workspace.invitations i
    WHERE i.workspace_id = p_workspace_id
      AND i.role = p_role
      AND i.accepted_by = workspace.current_subject()
      AND i.accepted_at = now()
  )
$function$;

CREATE FUNCTION workspace.preview_invitation(p_token_hash text, p_email text)
RETURNS TABLE (
  id uuid, workspace_id uuid, workspace_name varchar, role text,
  invited_by uuid, expires_at timestamptz
)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, workspace AS $function$
  SELECT i.id, i.workspace_id, w.name, i.role, i.invited_by, i.expires_at
  FROM workspace.invitations i
  JOIN workspace.workspaces w ON w.id = i.workspace_id
  WHERE i.token_hash = p_token_hash
    AND i.email = lower(p_email)
    AND i.accepted_at IS NULL
    AND i.revoked_at IS NULL
    AND i.expires_at > now()
$function$;

CREATE FUNCTION workspace.claim_invitation(p_token_hash text, p_email text)
RETURNS TABLE (id uuid, workspace_id uuid, role text)
LANGUAGE sql VOLATILE SECURITY DEFINER SET search_path = pg_catalog, workspace AS $function$
  UPDATE workspace.invitations i
  SET accepted_at = now(), accepted_by = workspace.current_subject()
  WHERE i.id = (
    SELECT c.id FROM workspace.invitations c
    WHERE c.token_hash = p_token_hash
      AND c.email = lower(p_email)
      AND c.accepted_at IS NULL
      AND c.revoked_at IS NULL
      AND c.expires_at > now()
    FOR UPDATE
  )
  RETURNING i.id, i.workspace_id, i.role
$function$
"""

MEMBERSHIP_TABLES = ("invitations", "workspace_resources", "code_projects")
CODE_SESSIONS_CONDITION = (
    "EXISTS (SELECT 1 FROM workspace.code_projects p WHERE p.id = code_project_id)"
)
MEMBER_CONDITION = "workspace.is_member(workspace_id)"
POLICIES = (
    (
        "workspaces",
        "member_access",
        "workspace.is_member(id) OR owner_user_id = workspace.current_subject()",
        None,
    ),
    (
        "members",
        "member_access",
        MEMBER_CONDITION,
        (
            f"{MEMBER_CONDITION} OR workspace.is_workspace_creator(workspace_id)"
            " OR (user_id = workspace.current_subject()"
            " AND workspace.holds_claimed_invitation(workspace_id, role))"
        ),
    ),
    *((table, "member_access", MEMBER_CONDITION, None) for table in MEMBERSHIP_TABLES),
    ("code_sessions", "member_access", CODE_SESSIONS_CONDITION, None),
)
RLS_TABLES = tuple(table for table, *_ in POLICIES)
SYSTEM_TABLES = ("event_outbox", "processed_events", "privacy_requests")
APP_AND_MAINTENANCE_DML = (*RLS_TABLES, *SYSTEM_TABLES)

STATIC_GRANTS = (
    f"GRANT SELECT, INSERT ON workspace.audit_log TO {APP}, {MAINTENANCE}",
    f"GRANT UPDATE (forwarded_at) ON workspace.audit_log TO {APP}",
    f"GRANT UPDATE (subject_sub, ip_prefix), DELETE ON workspace.audit_log TO {MAINTENANCE}",
)


def _create_policies(connection: Connection) -> None:
    for table, name, using, check in POLICIES:
        connection.exec_driver_sql(f"ALTER TABLE workspace.{table} ENABLE ROW LEVEL SECURITY")
        connection.exec_driver_sql(
            f"CREATE POLICY {name} ON workspace.{table} FOR ALL TO {APP}"
            f" USING ({using}) WITH CHECK ({check or using})"
        )
        connection.exec_driver_sql(
            f"CREATE POLICY maintenance_access ON workspace.{table} FOR ALL TO {MAINTENANCE}"
            " USING (true) WITH CHECK (true)"
        )


def _require_roles(connection: Connection) -> None:
    present = {row[0] for row in connection.exec_driver_sql("SELECT rolname FROM pg_roles")}
    missing = [role for role in ROLES if role not in present]
    if missing:
        raise RuntimeError(
            "Brak ról PostgreSQL wymaganych przez schemat workspace (zakłada je platforma): "
            + ", ".join(missing)
        )


def _grant_roles(connection: Connection) -> None:
    for role in ROLES:
        connection.exec_driver_sql(f"GRANT USAGE ON SCHEMA workspace TO {role}")
    for table in APP_AND_MAINTENANCE_DML:
        connection.exec_driver_sql(
            f"GRANT SELECT, INSERT, UPDATE, DELETE ON workspace.{table} TO {APP}, {MAINTENANCE}"
        )
    for statement in STATIC_GRANTS:
        connection.exec_driver_sql(statement)
    for function in FUNCTIONS:
        connection.exec_driver_sql(f"REVOKE EXECUTE ON FUNCTION {function} FROM PUBLIC")
        connection.exec_driver_sql(f"GRANT EXECUTE ON FUNCTION {function} TO {APP}, {MAINTENANCE}")


def upgrade() -> None:
    connection = op.get_bind()
    _require_roles(connection)
    connection.exec_driver_sql(CREATE_FUNCTIONS)
    _create_policies(connection)
    _grant_roles(connection)


def downgrade() -> None:
    connection = op.get_bind()
    for table in RLS_TABLES:
        connection.exec_driver_sql(f"DROP POLICY member_access ON workspace.{table}")
        connection.exec_driver_sql(f"DROP POLICY maintenance_access ON workspace.{table}")
        connection.exec_driver_sql(f"ALTER TABLE workspace.{table} DISABLE ROW LEVEL SECURITY")
    for table in (*APP_AND_MAINTENANCE_DML, "audit_log"):
        connection.exec_driver_sql(f"REVOKE ALL ON workspace.{table} FROM {APP}, {MAINTENANCE}")
    for role in ROLES:
        connection.exec_driver_sql(f"REVOKE USAGE ON SCHEMA workspace FROM {role}")
    for function in (*FUNCTIONS, "workspace.current_subject()"):
        connection.exec_driver_sql(f"DROP FUNCTION {function}")
