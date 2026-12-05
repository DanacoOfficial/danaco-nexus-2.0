# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele workspace_links, audit_log, event_outbox, processed_events i privacy_requests.

Revision ID: 0003
Revises: 0002
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

CREATE_WORKSPACE_LINKS = """
CREATE TABLE builder.workspace_links (
  workspace_id uuid NOT NULL,
  resource_type text NOT NULL,
  resource_id uuid NOT NULL,
  user_id uuid NOT NULL,
  attached_by uuid NOT NULL,
  attached_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT pk_workspace_links PRIMARY KEY (workspace_id, resource_type, resource_id),
  CONSTRAINT ck_workspace_links_resource_type CHECK (resource_type IN ('site', 'app_instance'))
);
CREATE INDEX ix_workspace_links_resource ON builder.workspace_links (resource_type, resource_id);
"""

CREATE_AUDIT_LOG = """
CREATE TABLE builder.audit_log (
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
  CONSTRAINT ck_audit_log_component CHECK (component = 'builder'),
  CONSTRAINT ck_audit_log_outcome CHECK (outcome IN ('success', 'denied', 'failed')),
  CONSTRAINT ck_audit_log_actor_type
    CHECK (actor_type IN ('user', 'agent_run', 'operator', 'system'))
);
CREATE INDEX audit_log_subject ON builder.audit_log (subject_sub, time DESC);
CREATE INDEX audit_log_action ON builder.audit_log (action, time);
CREATE INDEX audit_log_pending ON builder.audit_log (time) WHERE forwarded_at IS NULL;
"""

CREATE_EVENT_TABLES = """
CREATE TABLE builder.event_outbox (
  id uuid PRIMARY KEY,
  stream text NOT NULL,
  envelope jsonb NOT NULL,
  attempts integer NOT NULL DEFAULT 0,
  last_error text,
  created_at timestamptz NOT NULL DEFAULT now(),
  published_at timestamptz,
  CONSTRAINT ck_event_outbox_attempts CHECK (attempts >= 0)
);
CREATE INDEX ix_event_outbox_unpublished ON builder.event_outbox (created_at)
  WHERE published_at IS NULL;

CREATE TABLE builder.processed_events (
  group_name text NOT NULL,
  event_id uuid NOT NULL,
  processed_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT pk_processed_events PRIMARY KEY (group_name, event_id)
);
CREATE INDEX ix_processed_events_processed ON builder.processed_events (processed_at);
"""

CREATE_PRIVACY_REQUESTS = """
CREATE TABLE builder.privacy_requests (
  id uuid PRIMARY KEY,
  kind text NOT NULL,
  user_id uuid NOT NULL,
  status text NOT NULL,
  counts jsonb NOT NULL DEFAULT '{}'::jsonb,
  error_code text,
  started_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  CONSTRAINT ck_privacy_requests_kind CHECK (kind IN ('purge', 'export')),
  CONSTRAINT ck_privacy_requests_status CHECK (status IN ('running', 'completed', 'failed'))
);
CREATE INDEX ix_privacy_requests_user ON builder.privacy_requests (user_id);
CREATE INDEX ix_privacy_requests_status ON builder.privacy_requests (status);
"""

STATEMENTS = (
    CREATE_WORKSPACE_LINKS,
    CREATE_AUDIT_LOG,
    CREATE_EVENT_TABLES,
    CREATE_PRIVACY_REQUESTS,
)
TABLES = (
    "privacy_requests",
    "processed_events",
    "event_outbox",
    "audit_log",
    "workspace_links",
)


def upgrade() -> None:
    connection = op.get_bind()
    for statement in STATEMENTS:
        connection.exec_driver_sql(statement)


def downgrade() -> None:
    connection = op.get_bind()
    for table in TABLES:
        connection.exec_driver_sql(f"DROP TABLE builder.{table}")
