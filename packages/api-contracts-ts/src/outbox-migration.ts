// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/outbox-migration.ts
// Responsibility:   Implements outbox-migration.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
const IDENTIFIER = /^[a-z_][a-z0-9_]*$/;

function checkSchema(schema: string): string {
  if (!IDENTIFIER.test(schema)) throw new Error(`niepoprawna nazwa schematu: ${schema}`);
  return schema;
}

/** Funkcja zwraca wzorcową migrację tabel `event_outbox` i `processed_events` (overview.md, załącznik „Koperta
/** zdarzeń i publikacja”), odpowiednik wersji Alembic. */
export function outboxUpgradeSql(schema = "app"): string {
  const s = checkSchema(schema);
  return `CREATE TABLE ${s}.event_outbox (
  id uuid PRIMARY KEY,
  stream text NOT NULL,
  envelope jsonb NOT NULL,
  attempts integer NOT NULL DEFAULT 0,
  last_error text,
  created_at timestamptz NOT NULL DEFAULT now(),
  published_at timestamptz
);
CREATE INDEX event_outbox_pending ON ${s}.event_outbox (created_at) WHERE published_at IS NULL;
CREATE TABLE ${s}.processed_events (
  group_name text NOT NULL,
  event_id uuid NOT NULL,
  processed_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (group_name, event_id)
);
`;
}

export function outboxDowngradeSql(schema = "app"): string {
  const s = checkSchema(schema);
  return `DROP TABLE ${s}.processed_events;
DROP INDEX ${s}.event_outbox_pending;
DROP TABLE ${s}.event_outbox;
`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
