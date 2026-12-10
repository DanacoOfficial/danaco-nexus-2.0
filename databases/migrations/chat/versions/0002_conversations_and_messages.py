# phase: expand
"""Tabele rozmów, członkostwa, wiadomości, kursorów odczytu, ustawień i blokad w schemacie `app`.

Model danych opisuje rozdział „Model danych” w `docs/architecture/chat.md`. Rozmowa `direct` ma
klucz `direct_key` (posortowana para `sub` złączona znakiem `:`), więc para kont ma najwyżej jedną
rozmowę bezpośrednią. Numer `seq` wiadomości rośnie w obrębie rozmowy bez luk, a para
(`sender_id`, `client_msg_id`) zapewnia idempotencję wysyłki.
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

CREATE_TABLES = """
CREATE TABLE app.chat_conversations (
  id uuid PRIMARY KEY,
  kind text NOT NULL,
  title text,
  created_by text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  last_seq bigint NOT NULL DEFAULT 0,
  last_message_at timestamptz,
  direct_key text UNIQUE,
  closed_at timestamptz,
  version integer NOT NULL DEFAULT 1,
  CONSTRAINT ck_chat_conversations_kind CHECK (kind IN ('direct', 'group')),
  CONSTRAINT ck_chat_conversations_direct_key CHECK ((kind = 'direct') = (direct_key IS NOT NULL)),
  CONSTRAINT ck_chat_conversations_title CHECK (title IS NULL OR char_length(title) <= 120)
);
CREATE INDEX chat_conversations_last_message ON app.chat_conversations (last_message_at);

CREATE TABLE app.chat_members (
  conversation_id uuid NOT NULL REFERENCES app.chat_conversations (id) ON DELETE CASCADE,
  user_id text NOT NULL,
  role text NOT NULL DEFAULT 'member',
  state text NOT NULL DEFAULT 'active',
  joined_at timestamptz NOT NULL DEFAULT now(),
  left_at timestamptz,
  first_visible_seq bigint NOT NULL DEFAULT 1,
  muted_until timestamptz,
  notify_level text NOT NULL DEFAULT 'all',
  archived_at timestamptz,
  hidden_at timestamptz,
  PRIMARY KEY (conversation_id, user_id),
  CONSTRAINT ck_chat_members_role CHECK (role IN ('owner', 'admin', 'member')),
  CONSTRAINT ck_chat_members_state CHECK (state IN ('active', 'request', 'left', 'removed')),
  CONSTRAINT ck_chat_members_notify CHECK (notify_level IN ('all', 'mentions', 'none'))
);
CREATE INDEX chat_members_user_state ON app.chat_members (user_id, state);

CREATE TABLE app.chat_messages (
  id uuid PRIMARY KEY,
  conversation_id uuid NOT NULL REFERENCES app.chat_conversations (id) ON DELETE CASCADE,
  seq bigint NOT NULL,
  sender_id text NOT NULL,
  client_msg_id uuid NOT NULL,
  kind text NOT NULL DEFAULT 'text',
  body text NOT NULL DEFAULT '',
  reply_to_id uuid,
  mentions text[] NOT NULL DEFAULT '{}',
  created_at timestamptz NOT NULL DEFAULT now(),
  edited_at timestamptz,
  deleted_at timestamptz,
  sender_deleted boolean NOT NULL DEFAULT false,
  UNIQUE (conversation_id, seq),
  UNIQUE (sender_id, client_msg_id),
  CONSTRAINT ck_chat_messages_kind CHECK (kind IN ('text', 'attachment', 'system')),
  CONSTRAINT ck_chat_messages_body CHECK (char_length(body) <= 4000)
);

CREATE TABLE app.chat_hidden_messages (
  message_id uuid NOT NULL REFERENCES app.chat_messages (id) ON DELETE CASCADE,
  user_id text NOT NULL,
  hidden_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (message_id, user_id)
);

CREATE TABLE app.chat_read_cursors (
  conversation_id uuid NOT NULL REFERENCES app.chat_conversations (id) ON DELETE CASCADE,
  user_id text NOT NULL,
  last_read_seq bigint NOT NULL DEFAULT 0,
  last_delivered_seq bigint NOT NULL DEFAULT 0,
  updated_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (conversation_id, user_id)
);

CREATE TABLE app.chat_user_settings (
  user_id text PRIMARY KEY,
  read_receipts boolean NOT NULL DEFAULT true,
  presence_visible boolean NOT NULL DEFAULT true,
  last_seen_visible boolean NOT NULL DEFAULT true,
  who_can_message text NOT NULL DEFAULT 'contacts_and_requests',
  CONSTRAINT ck_chat_user_settings_who CHECK (
    who_can_message IN ('contacts_and_requests', 'contacts_only')
  )
);

CREATE TABLE app.chat_blocks (
  blocker_id text NOT NULL,
  blocked_id text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (blocker_id, blocked_id)
);
CREATE INDEX chat_blocks_blocked ON app.chat_blocks (blocked_id);
"""

DROP_TABLES = """
DROP TABLE app.chat_blocks;
DROP TABLE app.chat_user_settings;
DROP TABLE app.chat_read_cursors;
DROP TABLE app.chat_hidden_messages;
DROP TABLE app.chat_messages;
DROP TABLE app.chat_members;
DROP TABLE app.chat_conversations;
"""


def upgrade() -> None:
    op.execute(CREATE_TABLES)


def downgrade() -> None:
    op.execute(DROP_TABLES)
