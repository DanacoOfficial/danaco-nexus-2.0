# phase: expand
"""Tabele zgłoszeń nadużyć i sankcji w schemacie `app`.

Zgłoszenie przechowuje kopię zgłoszonych wiadomości z chwili zgłoszenia (`evidence`), więc
późniejsza edycja albo usunięcie wiadomości nie zmienia materiału dla operatora. Sankcja `mute`
blokuje wysyłanie wiadomości do `until`, a `suspend` dodatkowo odbiera dostęp do brokera
WebSocket; `until` równe NULL oznacza sankcję bez końca.
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

CREATE_TABLES = """
CREATE TABLE app.chat_reports (
  id uuid PRIMARY KEY,
  reporter_id text,
  reported_user_id text NOT NULL,
  conversation_id uuid NOT NULL REFERENCES app.chat_conversations (id) ON DELETE CASCADE,
  message_ids uuid[] NOT NULL DEFAULT '{}',
  reason text NOT NULL,
  comment text,
  evidence jsonb NOT NULL DEFAULT '[]'::jsonb,
  state text NOT NULL DEFAULT 'open',
  created_at timestamptz NOT NULL DEFAULT now(),
  resolved_by text,
  resolved_at timestamptz,
  resolution text,
  resolution_reason text,
  CONSTRAINT ck_chat_reports_reason CHECK (reason IN ('spam', 'harassment', 'illegal', 'other')),
  CONSTRAINT ck_chat_reports_state CHECK (state IN ('open', 'actioned', 'dismissed')),
  CONSTRAINT ck_chat_reports_comment CHECK (comment IS NULL OR char_length(comment) <= 1000)
);
CREATE INDEX chat_reports_state ON app.chat_reports (state, created_at);

CREATE TABLE app.chat_sanctions (
  id uuid PRIMARY KEY,
  user_id text NOT NULL,
  kind text NOT NULL,
  until timestamptz,
  reason text NOT NULL,
  report_id uuid REFERENCES app.chat_reports (id) ON DELETE SET NULL,
  created_by text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT ck_chat_sanctions_kind CHECK (kind IN ('mute', 'suspend'))
);
CREATE INDEX chat_sanctions_user ON app.chat_sanctions (user_id, until);
"""

DROP_TABLES = """
DROP TABLE app.chat_sanctions;
DROP TABLE app.chat_reports;
"""


def upgrade() -> None:
    op.execute(CREATE_TABLES)


def downgrade() -> None:
    op.execute(DROP_TABLES)
