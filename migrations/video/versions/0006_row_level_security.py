"""Polityki RLS na tabelach z identyfikatorem konta (druga linia izolacji, solutions/13-r13.md I6).

Rola aplikacji ustawia na początku transakcji `SET LOCAL app.sub = '<uuid>'`; bez tego ustawienia
zapytanie nie widzi żadnych wierszy. Zadania systemowe używają roli z BYPASSRLS.

Revision ID: 0006
Revises: 0005
"""

from alembic import op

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


def _enable(table: str) -> None:
    op.execute(f"ALTER TABLE {SCHEMA}.{table} ENABLE ROW LEVEL SECURITY")


def _owner_policy(table: str, column: str) -> None:
    _enable(table)
    op.execute(
        f"CREATE POLICY {table}{POLICY_SUFFIX} ON {SCHEMA}.{table} "
        f"USING ({column} = {CURRENT_SUB}) WITH CHECK ({column} = {CURRENT_SUB})"
    )


def _parent_policy(table: str, condition: str) -> None:
    _enable(table)
    op.execute(
        f"CREATE POLICY {table}{POLICY_SUFFIX} ON {SCHEMA}.{table} "
        f"USING ({condition}) WITH CHECK ({condition})"
    )


def _voice_policies() -> None:
    _enable("voices")
    op.execute(
        f"CREATE POLICY voices{POLICY_SUFFIX} ON {SCHEMA}.voices "
        f"USING (owner_user_id = {CURRENT_SUB}) WITH CHECK (owner_user_id = {CURRENT_SUB})"
    )
    op.execute(
        f"CREATE POLICY voices_builtin_read ON {SCHEMA}.voices FOR SELECT "
        "USING (owner_user_id IS NULL)"
    )


def _audit_policies() -> None:
    _enable("audit_log")
    op.execute(
        f"CREATE POLICY audit_log_subject_read ON {SCHEMA}.audit_log FOR SELECT "
        f"USING (subject_sub = {CURRENT_SUB_TEXT})"
    )
    op.execute(f"CREATE POLICY audit_log_insert ON {SCHEMA}.audit_log FOR INSERT WITH CHECK (true)")


def upgrade() -> None:
    for table, column in OWNED_BY_COLUMN.items():
        _owner_policy(table, column)
    for table, condition in OWNED_THROUGH_PARENT.items():
        _parent_policy(table, condition)
    _voice_policies()
    _audit_policies()


def downgrade() -> None:
    policies = {
        **{table: [f"{table}{POLICY_SUFFIX}"] for table in OWNED_BY_COLUMN},
        **{table: [f"{table}{POLICY_SUFFIX}"] for table in OWNED_THROUGH_PARENT},
        "voices": ["voices_owner", "voices_builtin_read"],
        "audit_log": ["audit_log_subject_read", "audit_log_insert"],
    }
    for table, names in policies.items():
        for name in names:
            op.execute(f"DROP POLICY {name} ON {SCHEMA}.{table}")
        op.execute(f"ALTER TABLE {SCHEMA}.{table} DISABLE ROW LEVEL SECURITY")
