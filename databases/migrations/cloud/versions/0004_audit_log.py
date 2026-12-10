# phase: expand
"""Tabela `audit_log` w schemacie `app`: dziennik działań nieodwracalnych Nexus Cloud.

DDL według ADR 0013, rozdział 8.2 („Model wpisu”): wpis ma identyfikator UUIDv7, łańcuch skrótów
(`entry_hash` = SHA-256 z `prev_hash` i kanonicznego JSON wpisu) i znacznik przekazania do
magazynu centralnego (`forwarded_at`).
"""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

CREATE_AUDIT_LOG = """
CREATE TABLE app.audit_log (
  id uuid PRIMARY KEY,
  time timestamptz NOT NULL,
  component text NOT NULL,
  action text NOT NULL,
  outcome text NOT NULL,
  actor_type text NOT NULL,
  actor_id text,
  subject_sub text,
  org_id uuid,
  run_id uuid,
  request_id uuid,
  target_type text,
  target_id text,
  details jsonb NOT NULL DEFAULT '{}'::jsonb,
  ip_prefix cidr,
  auth_context jsonb,
  prev_hash bytea NOT NULL,
  entry_hash bytea NOT NULL,
  forwarded_at timestamptz,
  CONSTRAINT ck_audit_log_component CHECK (component = 'cloud'),
  CONSTRAINT ck_audit_log_outcome CHECK (outcome IN ('success', 'denied', 'failed')),
  CONSTRAINT ck_audit_log_actor_type
    CHECK (actor_type IN ('user', 'agent_run', 'operator', 'system'))
);
CREATE INDEX audit_log_subject ON app.audit_log (subject_sub, time DESC);
CREATE INDEX audit_log_action ON app.audit_log (action, time);
CREATE INDEX audit_log_pending ON app.audit_log (time) WHERE forwarded_at IS NULL;
"""


def upgrade() -> None:
    op.execute(CREATE_AUDIT_LOG)


def downgrade() -> None:
    op.execute("DROP TABLE app.audit_log")
