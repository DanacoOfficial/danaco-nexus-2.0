# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
# phase: expand
"""Tabele code_projects i code_sessions modułu Kod.

Revision ID: 0002
Revises: 0001
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

CREATE_CODE_PROJECTS = """
CREATE TABLE workspace.code_projects (
  id uuid PRIMARY KEY,
  workspace_id uuid NOT NULL,
  name varchar(64) NOT NULL,
  default_branch varchar(255) NOT NULL DEFAULT 'main',
  origin_url varchar(500),
  status text NOT NULL DEFAULT 'creating',
  size_bytes bigint NOT NULL DEFAULT 0,
  created_by uuid NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  updated_at timestamptz NOT NULL DEFAULT now(),
  deleted_at timestamptz,
  CONSTRAINT fk_code_projects_workspace FOREIGN KEY (workspace_id)
    REFERENCES workspace.workspaces (id) ON DELETE CASCADE,
  CONSTRAINT ck_code_projects_status CHECK (status IN ('creating', 'ready', 'failed', 'deleted')),
  CONSTRAINT ck_code_projects_size CHECK (size_bytes >= 0),
  CONSTRAINT ck_code_projects_name CHECK (name ~ '^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$')
);
CREATE UNIQUE INDEX uq_code_projects_name ON workspace.code_projects (workspace_id, name)
  WHERE deleted_at IS NULL;
CREATE INDEX ix_code_projects_workspace ON workspace.code_projects (workspace_id);
"""

CREATE_CODE_SESSIONS = """
CREATE TABLE workspace.code_sessions (
  id uuid PRIMARY KEY,
  code_project_id uuid NOT NULL,
  conversation_id uuid NOT NULL,
  mode text NOT NULL,
  branch varchar(255) NOT NULL,
  base_branch varchar(255) NOT NULL,
  worktree_path varchar(255),
  status text NOT NULL DEFAULT 'open',
  active_run_id uuid,
  last_run_id uuid,
  created_by uuid NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  closed_at timestamptz,
  CONSTRAINT fk_code_sessions_project FOREIGN KEY (code_project_id)
    REFERENCES workspace.code_projects (id) ON DELETE CASCADE,
  CONSTRAINT uq_code_sessions_conversation UNIQUE (conversation_id),
  CONSTRAINT ck_code_sessions_mode CHECK (mode IN ('shared', 'worktree')),
  CONSTRAINT ck_code_sessions_status CHECK (status IN ('open', 'merged', 'closed')),
  CONSTRAINT ck_code_sessions_worktree CHECK (
    (mode = 'worktree') = (worktree_path IS NOT NULL)
  ),
  CONSTRAINT ck_code_sessions_worktree_path CHECK (
    worktree_path IS NULL OR worktree_path ~ '^\\.nexus-sesje/[^/]+$'
  )
);
CREATE INDEX ix_code_sessions_project ON workspace.code_sessions (code_project_id);
CREATE UNIQUE INDEX uq_code_sessions_shared_active_run ON workspace.code_sessions (code_project_id)
  WHERE mode = 'shared' AND active_run_id IS NOT NULL;
"""

STATEMENTS = (CREATE_CODE_PROJECTS, CREATE_CODE_SESSIONS)
TABLES = ("code_sessions", "code_projects")


def upgrade() -> None:
    connection = op.get_bind()
    for statement in STATEMENTS:
        connection.exec_driver_sql(statement)


def downgrade() -> None:
    connection = op.get_bind()
    for table in TABLES:
        connection.exec_driver_sql(f"DROP TABLE workspace.{table}")
