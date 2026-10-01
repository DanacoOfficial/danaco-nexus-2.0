import {
  bigint,
  customType,
  date,
  index,
  integer,
  pgTable,
  primaryKey,
  text,
  timestamp,
  uuid,
} from 'drizzle-orm/pg-core';

const time = (name: string) => timestamp(name, { withTimezone: true });
const createdAt = time('created_at').notNull().defaultNow();
const bytea = customType<{ data: Buffer }>({ dataType: () => 'bytea' });

/** Rozmowy użytkownika; `user_id` pochodzi z tokenu Nexus Account (brak złączeń między bazami). */
export const conversations = pgTable(
  'conversations',
  {
    id: uuid('id').primaryKey(),
    userId: uuid('user_id').notNull(),
    title: text('title').notNull(),
    provider: text('provider').notNull(),
    model: text('model').notNull(),
    /** Instrukcja systemowa rozmowy (np. „odpowiadaj po polsku”). */
    systemPrompt: text('system_prompt'),
    createdAt,
    updatedAt: time('updated_at').notNull().defaultNow(),
    deletedAt: time('deleted_at'),
  },
  (table) => [index('conversations_user_updated').on(table.userId, table.updatedAt)],
);

export const messages = pgTable(
  'messages',
  {
    id: uuid('id').primaryKey(),
    conversationId: uuid('conversation_id')
      .notNull()
      .references(() => conversations.id, { onDelete: 'cascade' }),
    role: text('role', { enum: ['user', 'assistant', 'system'] }).notNull(),
    content: text('content').notNull(),
    provider: text('provider'),
    model: text('model'),
    inputTokens: integer('input_tokens'),
    outputTokens: integer('output_tokens'),
    finishReason: text('finish_reason'),
    createdAt,
  },
  (table) => [index('messages_conversation').on(table.conversationId, table.createdAt)],
);

/** Klucze API dostawców podane przez użytkownika — szyfrowane AES-256-GCM, poza podpowiedzią nigdy nie zwracane. */
export const providerKeys = pgTable(
  'provider_keys',
  {
    userId: uuid('user_id').notNull(),
    provider: text('provider').notNull(),
    keyEncrypted: bytea('key_encrypted').notNull(),
    keyHint: text('key_hint').notNull(),
    createdAt,
  },
  (table) => [primaryKey({ columns: [table.userId, table.provider] })],
);

/** Zużycie modeli serwerowych (z kluczami Nexus) — limity miesięczne planów; klucze użytkownika się nie liczą. */
export const usageDaily = pgTable(
  'usage_daily',
  {
    userId: uuid('user_id').notNull(),
    day: date('day', { mode: 'string' }).notNull(),
    inputTokens: bigint('input_tokens', { mode: 'number' }).notNull().default(0),
    outputTokens: bigint('output_tokens', { mode: 'number' }).notNull().default(0),
    requests: integer('requests').notNull().default(0),
  },
  (table) => [primaryKey({ columns: [table.userId, table.day] })],
);
