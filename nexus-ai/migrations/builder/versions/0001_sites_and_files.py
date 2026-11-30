# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele sites, blobs, pliki i wersje stron, publish_requests oraz deployments.

Revision ID: 0001
Revises:
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

CREATE_SITES = """
CREATE TABLE builder.sites (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id uuid NOT NULL,
  org_id uuid,
  address text NOT NULL,
  title text NOT NULL,
  description text NOT NULL DEFAULT '',
  kind text NOT NULL,
  template_ref text,
  conversation_id uuid,
  active_deployment_id uuid,
  retire_after timestamptz,
  suspended_reason text,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT ux_sites_address UNIQUE (address),
  CONSTRAINT ck_sites_address CHECK (address ~ '^[a-z0-9](?:[a-z0-9-]{0,46}[a-z0-9])?$'),
  CONSTRAINT ck_sites_kind CHECK (kind IN ('site_static', 'site_kit', 'app_static'))
);
CREATE INDEX ix_sites_user_updated ON builder.sites (user_id, updated_at DESC);
CREATE INDEX ix_sites_org ON builder.sites (org_id);
"""

CREATE_BLOBS = """
CREATE TABLE builder.blobs (
  user_id uuid NOT NULL,
  sha256 bytea NOT NULL,
  size bigint NOT NULL,
  media_type text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  orphaned_at timestamptz,
  CONSTRAINT pk_blobs PRIMARY KEY (user_id, sha256),
  CONSTRAINT ck_blobs_sha256 CHECK (length(sha256) = 32),
  CONSTRAINT ck_blobs_size CHECK (size >= 0)
);
CREATE INDEX ix_blobs_orphaned ON builder.blobs (orphaned_at) WHERE orphaned_at IS NOT NULL;
"""

CREATE_SITE_FILES = """
CREATE TABLE builder.site_files (
  site_id uuid NOT NULL,
  user_id uuid NOT NULL,
  path text NOT NULL,
  blob_sha256 bytea NOT NULL,
  size bigint NOT NULL,
  updated_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT pk_site_files PRIMARY KEY (site_id, path),
  CONSTRAINT fk_site_files_site FOREIGN KEY (site_id)
    REFERENCES builder.sites (id) ON DELETE CASCADE,
  CONSTRAINT fk_site_files_blob FOREIGN KEY (user_id, blob_sha256)
    REFERENCES builder.blobs (user_id, sha256),
  CONSTRAINT ck_site_files_size CHECK (size >= 0)
);
CREATE INDEX ix_site_files_blob ON builder.site_files (user_id, blob_sha256);
"""

CREATE_SITE_VERSIONS = """
CREATE TABLE builder.site_versions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  site_id uuid NOT NULL,
  number integer NOT NULL,
  note text NOT NULL DEFAULT '',
  created_by text NOT NULL,
  run_id uuid,
  file_count integer NOT NULL,
  total_size bigint NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT ux_site_versions_number UNIQUE (site_id, number),
  CONSTRAINT fk_site_versions_site FOREIGN KEY (site_id)
    REFERENCES builder.sites (id) ON DELETE CASCADE,
  CONSTRAINT ck_site_versions_created_by CHECK (created_by IN ('user', 'agent', 'system')),
  CONSTRAINT ck_site_versions_number CHECK (number >= 1),
  CONSTRAINT ck_site_versions_counts CHECK (file_count >= 0 AND total_size >= 0)
);
CREATE INDEX ix_site_versions_site_number ON builder.site_versions (site_id, number DESC);
"""

CREATE_SITE_VERSION_FILES = """
CREATE TABLE builder.site_version_files (
  version_id uuid NOT NULL,
  user_id uuid NOT NULL,
  path text NOT NULL,
  blob_sha256 bytea NOT NULL,
  size bigint NOT NULL,
  CONSTRAINT pk_site_version_files PRIMARY KEY (version_id, path),
  CONSTRAINT fk_site_version_files_version FOREIGN KEY (version_id)
    REFERENCES builder.site_versions (id) ON DELETE CASCADE,
  CONSTRAINT fk_site_version_files_blob FOREIGN KEY (user_id, blob_sha256)
    REFERENCES builder.blobs (user_id, sha256),
  CONSTRAINT ck_site_version_files_size CHECK (size >= 0)
);
CREATE INDEX ix_site_version_files_blob ON builder.site_version_files (user_id, blob_sha256);
"""

CREATE_PUBLISH_REQUESTS = """
CREATE TABLE builder.publish_requests (
  site_id uuid NOT NULL,
  kind text NOT NULL,
  target_version_id uuid,
  run_id uuid,
  note text NOT NULL DEFAULT '',
  findings jsonb NOT NULL DEFAULT '[]'::jsonb,
  requested_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT pk_publish_requests PRIMARY KEY (site_id, kind),
  CONSTRAINT fk_publish_requests_site FOREIGN KEY (site_id)
    REFERENCES builder.sites (id) ON DELETE CASCADE,
  CONSTRAINT ck_publish_requests_kind CHECK (kind IN ('publish', 'rollback'))
);
"""

CREATE_DEPLOYMENTS = """
CREATE TABLE builder.deployments (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  site_id uuid NOT NULL,
  version_id uuid NOT NULL,
  status text NOT NULL,
  created_by text NOT NULL,
  user_id uuid NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  activated_at timestamptz,
  ended_at timestamptz,
  CONSTRAINT fk_deployments_site FOREIGN KEY (site_id)
    REFERENCES builder.sites (id) ON DELETE CASCADE,
  CONSTRAINT fk_deployments_version FOREIGN KEY (version_id)
    REFERENCES builder.site_versions (id) DEFERRABLE INITIALLY DEFERRED,
  CONSTRAINT ck_deployments_status
    CHECK (status IN ('active', 'superseded', 'rolled_back', 'unpublished', 'failed')),
  CONSTRAINT ck_deployments_created_by CHECK (created_by IN ('user', 'agent', 'system'))
);
CREATE UNIQUE INDEX ux_deployments_active ON builder.deployments (site_id) WHERE status = 'active';
CREATE INDEX ix_deployments_site_created ON builder.deployments (site_id, created_at DESC);
ALTER TABLE builder.sites ADD CONSTRAINT fk_sites_active_deployment
  FOREIGN KEY (active_deployment_id) REFERENCES builder.deployments (id)
  DEFERRABLE INITIALLY DEFERRED;
"""

STATEMENTS = (
    CREATE_SITES,
    CREATE_BLOBS,
    CREATE_SITE_FILES,
    CREATE_SITE_VERSIONS,
    CREATE_SITE_VERSION_FILES,
    CREATE_PUBLISH_REQUESTS,
    CREATE_DEPLOYMENTS,
)
TABLES = (
    "deployments",
    "publish_requests",
    "site_version_files",
    "site_versions",
    "site_files",
    "blobs",
    "sites",
)


def upgrade() -> None:
    connection = op.get_bind()
    for statement in STATEMENTS:
        connection.exec_driver_sql(statement)


def downgrade() -> None:
    connection = op.get_bind()
    connection.exec_driver_sql(
        "ALTER TABLE builder.sites DROP CONSTRAINT fk_sites_active_deployment"
    )
    for table in TABLES:
        connection.exec_driver_sql(f"DROP TABLE builder.{table}")
