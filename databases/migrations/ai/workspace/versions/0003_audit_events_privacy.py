# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele audit_log, event_outbox, processed_events i privacy_requests.

Revision ID: 0003
Revises: 0002
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

CREATE_AUDIT_LOG = """
CREATE TABLE workspace.audit_log (
  id uuid PRIMARY KEY,
  time timestamptz NOT NULL,
  component text NOT NULL,
  action text NOT NULL,
  outcome text NOT NULL,
  actor_type text NOT NULL,
  actor_id text,
  subject_sub text NOT NULL,
  org_id uuid,
  run_id uuid,
  request_id text NOT NULL,
  target_type text NOT NULL,
  target_id text NOT NULL,
  details jsonb NOT NULL DEFAULT '{}'::jsonb,
  ip_prefix cidr,
  auth_context jsonb NOT NULL DEFAULT '{}'::jsonb,
  prev_hash bytea NOT NULL,
  entry_hash bytea NOT NULL,
  forwarded_at timestamptz,
  CONSTRAINT ck_audit_log_component CHECK (component = 'workspace'),
  CONSTRAINT ck_audit_log_outcome CHECK (outcome IN ('success', 'denied', 'failed')),
  CONSTRAINT ck_audit_log_actor_type
    CHECK (actor_type IN ('user', 'agent_run', 'operator', 'system'))
);
CREATE INDEX ix_audit_log_subject ON workspace.audit_log (subject_sub, time DESC);
CREATE INDEX ix_audit_log_action ON workspace.audit_log (action, time);
CREATE INDEX ix_audit_log_pending ON workspace.audit_log (forwarded_at)
  WHERE forwarded_at IS NULL;
"""

CREATE_EVENT_TABLES = """
CREATE TABLE workspace.event_outbox (
  id uuid PRIMARY KEY,
  stream text NOT NULL,
  envelope jsonb NOT NULL,
  attempts integer NOT NULL DEFAULT 0,
  last_error text,
  created_at timestamptz NOT NULL DEFAULT now(),
  published_at timestamptz,
  CONSTRAINT ck_event_outbox_attempts CHECK (attempts >= 0)
);
CREATE INDEX ix_event_outbox_unpublished ON workspace.event_outbox (created_at)
  WHERE published_at IS NULL;

CREATE TABLE workspace.processed_events (
  group_name text NOT NULL,
  event_id uuid NOT NULL,
  processed_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT pk_processed_events PRIMARY KEY (group_name, event_id)
);
"""

CREATE_PRIVACY_REQUESTS = """
CREATE TABLE workspace.privacy_requests (
  id uuid PRIMARY KEY,
  kind text NOT NULL,
  correlation_id uuid NOT NULL,
  user_id uuid NOT NULL,
  status text NOT NULL,
  counts jsonb NOT NULL DEFAULT '{}'::jsonb,
  error_code text,
  created_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  CONSTRAINT uq_privacy_requests_correlation UNIQUE (kind, correlation_id),
  CONSTRAINT ck_privacy_requests_kind CHECK (kind IN ('purge', 'export')),
  CONSTRAINT ck_privacy_requests_status CHECK (status IN ('running', 'done', 'failed'))
);
"""

STATEMENTS = (CREATE_AUDIT_LOG, CREATE_EVENT_TABLES, CREATE_PRIVACY_REQUESTS)
TABLES = ("privacy_requests", "processed_events", "event_outbox", "audit_log")


def upgrade() -> None:
    connection = op.get_bind()
    for statement in STATEMENTS:
        connection.exec_driver_sql(statement)


def downgrade() -> None:
    connection = op.get_bind()
    for table in TABLES:
        connection.exec_driver_sql(f"DROP TABLE workspace.{table}")
