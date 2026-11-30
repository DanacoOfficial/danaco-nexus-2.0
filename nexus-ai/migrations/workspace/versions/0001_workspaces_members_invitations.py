# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele workspaces, members, invitations i workspace_resources.

Revision ID: 0001
Revises:
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

CREATE_WORKSPACES = """
CREATE TABLE workspace.workspaces (
  id uuid PRIMARY KEY,
  kind text NOT NULL,
  org_id uuid,
  owner_user_id uuid NOT NULL,
  name varchar(120) NOT NULL,
  slug varchar(64) NOT NULL,
  description text NOT NULL DEFAULT '',
  status text NOT NULL DEFAULT 'active',
  cloud_folder_id text,
  memory_space_id uuid,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  archived_at timestamptz,
  deleted_at timestamptz,
  CONSTRAINT ck_workspaces_kind CHECK (kind IN ('personal', 'team', 'project')),
  CONSTRAINT ck_workspaces_status CHECK (status IN ('active', 'archived', 'deleted')),
  CONSTRAINT ck_workspaces_team_org CHECK (kind <> 'team' OR org_id IS NOT NULL)
);
CREATE UNIQUE INDEX uq_workspaces_personal_owner ON workspace.workspaces (owner_user_id)
  WHERE kind = 'personal';
CREATE UNIQUE INDEX uq_workspaces_team_org ON workspace.workspaces (org_id) WHERE kind = 'team';
CREATE UNIQUE INDEX uq_workspaces_org_slug ON workspace.workspaces (org_id, slug)
  WHERE org_id IS NOT NULL;
CREATE UNIQUE INDEX uq_workspaces_owner_slug ON workspace.workspaces (owner_user_id, slug)
  WHERE org_id IS NULL;
CREATE INDEX ix_workspaces_org ON workspace.workspaces (org_id);
"""

CREATE_MEMBERS = """
CREATE TABLE workspace.members (
  workspace_id uuid NOT NULL,
  user_id uuid NOT NULL,
  org_id uuid,
  role text NOT NULL,
  source text NOT NULL,
  added_by uuid,
  joined_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT pk_members PRIMARY KEY (workspace_id, user_id),
  CONSTRAINT fk_members_workspace FOREIGN KEY (workspace_id)
    REFERENCES workspace.workspaces (id) ON DELETE CASCADE,
  CONSTRAINT ck_members_role CHECK (role IN ('owner', 'admin', 'editor', 'viewer')),
  CONSTRAINT ck_members_source CHECK (source IN ('creator', 'invitation', 'org_sync', 'migration'))
);
CREATE INDEX ix_members_user ON workspace.members (user_id);
CREATE UNIQUE INDEX uq_members_single_owner ON workspace.members (workspace_id)
  WHERE role = 'owner';
"""

CREATE_INVITATIONS = """
CREATE TABLE workspace.invitations (
  id uuid PRIMARY KEY,
  token_hash char(64) NOT NULL,
  workspace_id uuid NOT NULL,
  email varchar(320) NOT NULL,
  role text NOT NULL,
  invited_by uuid NOT NULL,
  expires_at timestamptz NOT NULL,
  accepted_at timestamptz,
  accepted_by uuid,
  revoked_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT uq_invitations_token UNIQUE (token_hash),
  CONSTRAINT fk_invitations_workspace FOREIGN KEY (workspace_id)
    REFERENCES workspace.workspaces (id) ON DELETE CASCADE,
  CONSTRAINT ck_invitations_role CHECK (role IN ('admin', 'editor', 'viewer')),
  CONSTRAINT ck_invitations_email_lowercase CHECK (email = lower(email)),
  CONSTRAINT ck_invitations_token_hash CHECK (token_hash ~ '^[0-9a-f]{64}$')
);
CREATE UNIQUE INDEX uq_invitations_pending ON workspace.invitations (workspace_id, email)
  WHERE accepted_at IS NULL AND revoked_at IS NULL;
CREATE INDEX ix_invitations_email ON workspace.invitations (email);
"""

CREATE_RESOURCES = """
CREATE TABLE workspace.workspace_resources (
  id uuid PRIMARY KEY,
  workspace_id uuid NOT NULL,
  service text NOT NULL,
  resource_type text NOT NULL,
  resource_id text NOT NULL,
  title varchar(200) NOT NULL,
  added_by uuid NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  CONSTRAINT fk_workspace_resources_workspace FOREIGN KEY (workspace_id)
    REFERENCES workspace.workspaces (id) ON DELETE CASCADE,
  CONSTRAINT uq_workspace_resources_target
    UNIQUE (workspace_id, service, resource_type, resource_id),
  CONSTRAINT ck_workspace_resources_service CHECK (
    service IN ('agent', 'ai', 'memory', 'cloud', 'builder', 'studio', 'video', 'audio', 'agents')
  )
);
CREATE INDEX ix_workspace_resources_target
  ON workspace.workspace_resources (service, resource_type, resource_id);
"""

STATEMENTS = (CREATE_WORKSPACES, CREATE_MEMBERS, CREATE_INVITATIONS, CREATE_RESOURCES)
TABLES = ("workspace_resources", "invitations", "members", "workspaces")


def upgrade() -> None:
    connection = op.get_bind()
    for statement in STATEMENTS:
        connection.exec_driver_sql(statement)


def downgrade() -> None:
    connection = op.get_bind()
    for table in TABLES:
        connection.exec_driver_sql(f"DROP TABLE workspace.{table}")
