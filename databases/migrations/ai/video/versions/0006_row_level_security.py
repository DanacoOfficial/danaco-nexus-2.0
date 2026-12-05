# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Polityki RLS na tabelach z identyfikatorem konta.

Druga linia izolacji w bazie: pozycja „Druga linia w bazie: RLS na tabelach z `sub`”
w pliku dokumentacja/solutions/0013-security-and-gdpr.md.

Rola aplikacji ustawia na początku transakcji `SET LOCAL app.sub = '<uuid>'`; bez tego ustawienia
zapytanie nie widzi żadnych wierszy. Zadania systemowe używają roli z BYPASSRLS.

Revision ID: 0006
Revises: 0005
"""

from alembic import op
from sqlalchemy.engine import Connection

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None

SCHEMA = "media"
CURRENT_SUB = "nullif(current_setting('app.sub', true), '')::uuid"
CURRENT_SUB_TEXT = "nullif(current_setting('app.sub', true), '')"

OWNED_BY_COLUMN = {
    "projects": "user_id",
    "clips": "user_id",
    "renders": "user_id",
    "voice_consents": "user_id",
    "transcripts": "user_id",
    "workspace_links": "owner_user_id",
    "privacy_requests": "user_id",
    "usage_outbox": "user_id",
}
OWNED_THROUGH_PARENT = {
    "timelines": "project_id IN (SELECT id FROM media.projects)",
    "render_tasks": "render_id IN (SELECT id FROM media.renders)",
    "transcript_segments": "transcript_id IN (SELECT id FROM media.transcripts)",
}
POLICY_SUFFIX = "_owner"


def _enable(connection: Connection, table: str) -> None:
    connection.exec_driver_sql(f"ALTER TABLE {SCHEMA}.{table} ENABLE ROW LEVEL SECURITY")


def _owner_policy(connection: Connection, table: str, column: str) -> None:
    _enable(connection, table)
    connection.exec_driver_sql(
        f"CREATE POLICY {table}{POLICY_SUFFIX} ON {SCHEMA}.{table} "
        f"USING ({column} = {CURRENT_SUB}) WITH CHECK ({column} = {CURRENT_SUB})"
    )


def _parent_policy(connection: Connection, table: str, condition: str) -> None:
    _enable(connection, table)
    connection.exec_driver_sql(
        f"CREATE POLICY {table}{POLICY_SUFFIX} ON {SCHEMA}.{table} "
        f"USING ({condition}) WITH CHECK ({condition})"
    )


def _voice_policies(connection: Connection) -> None:
    _enable(connection, "voices")
    connection.exec_driver_sql(
        f"CREATE POLICY voices{POLICY_SUFFIX} ON {SCHEMA}.voices "
        f"USING (owner_user_id = {CURRENT_SUB}) WITH CHECK (owner_user_id = {CURRENT_SUB})"
    )
    connection.exec_driver_sql(
        f"CREATE POLICY voices_builtin_read ON {SCHEMA}.voices FOR SELECT "
        "USING (owner_user_id IS NULL)"
    )


def _audit_policies(connection: Connection) -> None:
    _enable(connection, "audit_log")
    connection.exec_driver_sql(
        f"CREATE POLICY audit_log_subject_read ON {SCHEMA}.audit_log FOR SELECT "
        f"USING (subject_sub = {CURRENT_SUB_TEXT})"
    )
    connection.exec_driver_sql(
        f"CREATE POLICY audit_log_insert ON {SCHEMA}.audit_log FOR INSERT WITH CHECK (true)"
    )


def upgrade() -> None:
    connection = op.get_bind()
    for table, column in OWNED_BY_COLUMN.items():
        _owner_policy(connection, table, column)
    for table, condition in OWNED_THROUGH_PARENT.items():
        _parent_policy(connection, table, condition)
    _voice_policies(connection)
    _audit_policies(connection)


def downgrade() -> None:
    connection = op.get_bind()
    policies = {
        **{table: [f"{table}{POLICY_SUFFIX}"] for table in OWNED_BY_COLUMN},
        **{table: [f"{table}{POLICY_SUFFIX}"] for table in OWNED_THROUGH_PARENT},
        "voices": ["voices_owner", "voices_builtin_read"],
        "audit_log": ["audit_log_subject_read", "audit_log_insert"],
    }
    for table, names in policies.items():
        for name in names:
            connection.exec_driver_sql(f"DROP POLICY {name} ON {SCHEMA}.{table}")
        connection.exec_driver_sql(f"ALTER TABLE {SCHEMA}.{table} DISABLE ROW LEVEL SECURITY")
