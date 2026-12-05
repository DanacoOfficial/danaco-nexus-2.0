# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele builds, app_instances, app_instance_updates, domains i usage_reports.

Revision ID: 0002
Revises: 0001
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

CREATE_BUILDS = """
CREATE TABLE builder.builds (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  site_id uuid NOT NULL,
  user_id uuid NOT NULL,
  task_id uuid NOT NULL,
  run_id uuid,
  status text NOT NULL,
  input_version_id uuid NOT NULL,
  output_version_id uuid,
  duration_ms integer,
  log_ref text,
  created_at timestamptz NOT NULL DEFAULT now(),
  finished_at timestamptz,
  CONSTRAINT ux_builds_task UNIQUE (task_id),
  CONSTRAINT fk_builds_site FOREIGN KEY (site_id)
    REFERENCES builder.sites (id) ON DELETE CASCADE,
  CONSTRAINT fk_builds_input_version FOREIGN KEY (input_version_id)
    REFERENCES builder.site_versions (id) DEFERRABLE INITIALLY DEFERRED,
  CONSTRAINT fk_builds_output_version FOREIGN KEY (output_version_id)
    REFERENCES builder.site_versions (id) DEFERRABLE INITIALLY DEFERRED,
  CONSTRAINT ck_builds_status
    CHECK (status IN ('starting', 'running', 'succeeded', 'failed', 'cancelled')),
  CONSTRAINT ck_builds_duration CHECK (duration_ms IS NULL OR duration_ms >= 0)
);
CREATE UNIQUE INDEX ux_builds_site_in_progress ON builder.builds (site_id)
  WHERE status IN ('starting', 'running');
CREATE INDEX ix_builds_site_created ON builder.builds (site_id, created_at DESC);
CREATE INDEX ix_builds_status ON builder.builds (status);
"""

CREATE_APP_INSTANCES = """
CREATE TABLE builder.app_instances (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL,
  org_id uuid,
  name text NOT NULL,
  app_type text NOT NULL,
  program_name text NOT NULL,
  program_version text NOT NULL,
  status text NOT NULL,
  "system_user" text NOT NULL,
  port integer NOT NULL,
  db_engine text NOT NULL,
  db_name text NOT NULL,
  data_path text NOT NULL,
  default_hostname text NOT NULL,
  resource_profile text NOT NULL,
  update_channel text NOT NULL,
  update_window text NOT NULL,
  oidc_client_id text,
  retire_after timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  CONSTRAINT ux_app_instances_system_user UNIQUE ("system_user"),
  CONSTRAINT ux_app_instances_default_hostname UNIQUE (default_hostname),
  CONSTRAINT ck_app_instances_status CHECK (status IN (
    'awaiting_confirmation', 'provisioning', 'running', 'stopped', 'updating', 'suspended',
    'failed', 'deleting', 'deleted')),
  CONSTRAINT ck_app_instances_db_engine CHECK (db_engine IN ('postgresql', 'mariadb', 'sqlite')),
  CONSTRAINT ck_app_instances_update_channel CHECK (update_channel IN ('patch', 'minor', 'manual')),
  CONSTRAINT ck_app_instances_port CHECK (port BETWEEN 1 AND 65535)
);
CREATE UNIQUE INDEX ux_app_instances_port ON builder.app_instances (port)
  WHERE status <> 'deleted';
CREATE INDEX ix_app_instances_user ON builder.app_instances (user_id);
CREATE INDEX ix_app_instances_status ON builder.app_instances (status);
"""

CREATE_APP_INSTANCE_UPDATES = """
CREATE TABLE builder.app_instance_updates (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  instance_id uuid NOT NULL,
  from_version text NOT NULL,
  to_version text NOT NULL,
  status text NOT NULL,
  rollback_point_ref text,
  log_ref text NOT NULL,
  scheduled_for timestamptz NOT NULL,
  started_at timestamptz,
  finished_at timestamptz,
  CONSTRAINT fk_app_instance_updates_instance FOREIGN KEY (instance_id)
    REFERENCES builder.app_instances (id) ON DELETE CASCADE,
  CONSTRAINT ck_app_instance_updates_status
    CHECK (status IN ('scheduled', 'running', 'succeeded', 'failed', 'reverted'))
);
CREATE INDEX ix_app_instance_updates_instance_scheduled
  ON builder.app_instance_updates (instance_id, scheduled_for DESC);
"""

CREATE_DOMAINS = """
CREATE TABLE builder.domains (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL,
  org_id uuid,
  hostname text NOT NULL,
  target_kind text NOT NULL,
  site_id uuid,
  instance_id uuid,
  verification_token text NOT NULL,
  status text NOT NULL,
  missing_records jsonb NOT NULL DEFAULT '[]'::jsonb,
  redirect_www boolean NOT NULL DEFAULT false,
  dns_checked_at timestamptz,
  cert_status text NOT NULL,
  cert_expires_at timestamptz,
  failure_count integer NOT NULL DEFAULT 0,
  created_at timestamptz NOT NULL DEFAULT now(),
  removed_at timestamptz,
  CONSTRAINT fk_domains_site FOREIGN KEY (site_id)
    REFERENCES builder.sites (id) ON DELETE SET NULL,
  CONSTRAINT fk_domains_instance FOREIGN KEY (instance_id)
    REFERENCES builder.app_instances (id) ON DELETE SET NULL,
  CONSTRAINT ck_domains_hostname CHECK (hostname = lower(hostname)),
  CONSTRAINT ck_domains_target_kind CHECK (target_kind IN ('site', 'instance')),
  CONSTRAINT ck_domains_status
    CHECK (status IN ('pending_dns', 'verified', 'active', 'failed', 'removed')),
  CONSTRAINT ck_domains_failure_count CHECK (failure_count >= 0),
  CONSTRAINT ck_domains_target CHECK (
    (target_kind = 'site' AND instance_id IS NULL
      AND (site_id IS NOT NULL OR status IN ('failed', 'removed')))
    OR (target_kind = 'instance' AND site_id IS NULL
      AND (instance_id IS NOT NULL OR status IN ('failed', 'removed')))
  )
);
CREATE UNIQUE INDEX ux_domains_hostname ON builder.domains (hostname) WHERE status <> 'removed';
CREATE INDEX ix_domains_status_checked ON builder.domains (status, dns_checked_at);
CREATE INDEX ix_domains_user ON builder.domains (user_id);
"""

CREATE_DOMAIN_TARGET_TRIGGER = """
CREATE FUNCTION builder.fail_domain_without_target() RETURNS trigger
LANGUAGE plpgsql AS $function$
BEGIN
  IF NEW.status NOT IN ('failed', 'removed')
     AND ((NEW.site_id IS NULL AND OLD.site_id IS NOT NULL)
          OR (NEW.instance_id IS NULL AND OLD.instance_id IS NOT NULL)) THEN
    NEW.status := 'failed';
  END IF;
  RETURN NEW;
END;
$function$;
CREATE TRIGGER trg_domains_fail_without_target
  BEFORE UPDATE OF site_id, instance_id ON builder.domains
  FOR EACH ROW EXECUTE FUNCTION builder.fail_domain_without_target();
"""

CREATE_USAGE_REPORTS = """
CREATE TABLE builder.usage_reports (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL,
  org_id uuid,
  metric text NOT NULL,
  quantity numeric NOT NULL,
  period_start timestamptz NOT NULL,
  period_end timestamptz NOT NULL,
  billing_ref text,
  reported_at timestamptz,
  CONSTRAINT ux_usage_reports_period UNIQUE (user_id, metric, period_start),
  CONSTRAINT ck_usage_reports_quantity CHECK (quantity >= 0),
  CONSTRAINT ck_usage_reports_period CHECK (period_end > period_start)
);
CREATE INDEX ix_usage_reports_unreported ON builder.usage_reports (reported_at)
  WHERE reported_at IS NULL;
"""

STATEMENTS = (
    CREATE_BUILDS,
    CREATE_APP_INSTANCES,
    CREATE_APP_INSTANCE_UPDATES,
    CREATE_DOMAINS,
    CREATE_DOMAIN_TARGET_TRIGGER,
    CREATE_USAGE_REPORTS,
)
DROP_STATEMENTS = (
    "DROP TABLE builder.usage_reports",
    "DROP TABLE builder.domains",
    "DROP FUNCTION builder.fail_domain_without_target()",
    "DROP TABLE builder.app_instance_updates",
    "DROP TABLE builder.app_instances",
    "DROP TABLE builder.builds",
)


def upgrade() -> None:
    connection = op.get_bind()
    for statement in STATEMENTS:
        connection.exec_driver_sql(statement)


def downgrade() -> None:
    connection = op.get_bind()
    for statement in DROP_STATEMENTS:
        connection.exec_driver_sql(statement)
