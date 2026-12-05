# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Izolacja wierszy (RLS) i uprawnienia ról schematu builder.

Role (builder_app, builder_hosting, nexus_builder_maintenance, builder_helper) zakłada
platforma; migracja tylko nadaje im uprawnienia. Rola migratora nie ma CREATEROLE.

Revision ID: 0004
Revises: 0003
"""

from alembic import op
from sqlalchemy.engine import Connection

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

APP = "builder_app"
HOSTING = "builder_hosting"
MAINTENANCE = "nexus_builder_maintenance"
HELPER = "builder_helper"
ROLES = (APP, HOSTING, MAINTENANCE, HELPER)

OWNER_TABLES = (
    "sites",
    "blobs",
    "site_files",
    "site_version_files",
    "deployments",
    "builds",
    "domains",
    "app_instances",
    "usage_reports",
    "workspace_links",
    "privacy_requests",
)
OWNER_CONDITION = "user_id = builder.current_subject()"
PARENT_CONDITIONS = {
    "site_versions": "EXISTS (SELECT 1 FROM builder.sites s WHERE s.id = site_id)",
    "publish_requests": "EXISTS (SELECT 1 FROM builder.sites s WHERE s.id = site_id)",
    "app_instance_updates": (
        "EXISTS (SELECT 1 FROM builder.app_instances i WHERE i.id = instance_id)"
    ),
}
DML_TABLES = (*OWNER_TABLES, *PARENT_CONDITIONS, "event_outbox", "processed_events")

CREATE_CURRENT_SUBJECT = """
CREATE FUNCTION builder.current_subject() RETURNS uuid
LANGUAGE sql STABLE AS $function$
  SELECT nullif(current_setting('app.sub', true), '')::uuid
$function$
"""

# Hosting czyta tylko to, co potrzebne do serwowania publicznych stron; helper tylko instancje.
READ_POLICIES = (
    (HOSTING, "sites", "true"),
    (HOSTING, "deployments", "true"),
    (HOSTING, "site_version_files", "true"),
    (HOSTING, "domains", "true"),
    (HELPER, "app_instances", "true"),
    (HELPER, "app_instance_updates", "true"),
    (HELPER, "domains", "target_kind = 'instance'"),
)
HELPER_WRITE_POLICIES = ("app_instances", "app_instance_updates")
STATIC_GRANTS = (
    (
        f"GRANT SELECT ON builder.sites, builder.deployments, builder.site_version_files,"
        f" builder.domains TO {HOSTING}"
    ),
    (
        f"GRANT SELECT ON builder.app_instances, builder.app_instance_updates, builder.domains"
        f" TO {HELPER}"
    ),
    f"GRANT UPDATE (status, updated_at, deleted_at) ON builder.app_instances TO {HELPER}",
    (
        f"GRANT UPDATE (status, started_at, finished_at, rollback_point_ref)"
        f" ON builder.app_instance_updates TO {HELPER}"
    ),
    f"GRANT SELECT, INSERT ON builder.audit_log TO {APP}, {MAINTENANCE}",
    f"GRANT UPDATE (forwarded_at) ON builder.audit_log TO {APP}",
    f"GRANT UPDATE (subject_sub, ip_prefix), DELETE ON builder.audit_log TO {MAINTENANCE}",
)


def _policies() -> list[tuple[str, str, str]]:
    """Krotki: tabela, nazwa polityki, pełna instrukcja CREATE POLICY."""
    conditions = {table: OWNER_CONDITION for table in OWNER_TABLES} | PARENT_CONDITIONS
    policies = [
        (
            table,
            "owner_access",
            (
                f"CREATE POLICY owner_access ON builder.{table} FOR ALL TO {APP}"
                f" USING ({condition}) WITH CHECK ({condition})"
            ),
        )
        for table, condition in conditions.items()
    ]
    policies += [
        (
            table,
            f"{role}_read",
            (
                f"CREATE POLICY {role}_read ON builder.{table} FOR SELECT TO {role}"
                f" USING ({condition})"
            ),
        )
        for role, table, condition in READ_POLICIES
    ]
    policies += [
        (
            table,
            f"{HELPER}_update",
            (
                f"CREATE POLICY {HELPER}_update ON builder.{table} FOR UPDATE TO {HELPER}"
                " USING (true) WITH CHECK (true)"
            ),
        )
        for table in HELPER_WRITE_POLICIES
    ]
    return policies


def _require_roles(connection: Connection) -> None:
    present = {row[0] for row in connection.exec_driver_sql("SELECT rolname FROM pg_roles")}
    missing = [role for role in ROLES if role not in present]
    if missing:
        raise RuntimeError(
            "Brak ról PostgreSQL wymaganych przez schemat builder (zakłada je platforma): "
            + ", ".join(missing)
        )


def _grant_roles(connection: Connection) -> None:
    for role in ROLES:
        connection.exec_driver_sql(f"GRANT USAGE ON SCHEMA builder TO {role}")
    for table in DML_TABLES:
        connection.exec_driver_sql(
            f"GRANT SELECT, INSERT, UPDATE, DELETE ON builder.{table} TO {APP}, {MAINTENANCE}"
        )
    for statement in STATIC_GRANTS:
        connection.exec_driver_sql(statement)


def upgrade() -> None:
    connection = op.get_bind()
    _require_roles(connection)
    connection.exec_driver_sql(CREATE_CURRENT_SUBJECT)
    policies = _policies()
    for table in dict.fromkeys(table for table, _, _ in policies):
        connection.exec_driver_sql(f"ALTER TABLE builder.{table} ENABLE ROW LEVEL SECURITY")
    for _, _, statement in policies:
        connection.exec_driver_sql(statement)
    _grant_roles(connection)


def downgrade() -> None:
    connection = op.get_bind()
    policies = _policies()
    for table, name, _ in policies:
        connection.exec_driver_sql(f"DROP POLICY {name} ON builder.{table}")
    for table in dict.fromkeys(table for table, _, _ in policies):
        connection.exec_driver_sql(f"ALTER TABLE builder.{table} DISABLE ROW LEVEL SECURITY")
    for table in (*DML_TABLES, "audit_log"):
        connection.exec_driver_sql(f"REVOKE ALL ON builder.{table} FROM {', '.join(ROLES)}")
    for role in ROLES:
        connection.exec_driver_sql(f"REVOKE USAGE ON SCHEMA builder FROM {role}")
    connection.exec_driver_sql("DROP FUNCTION builder.current_subject()")
