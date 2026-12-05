// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/sql.ts
// Responsibility:   Implements sql.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export const SCHEMA = "app";
export const OUTBOX_CHANNEL = "event_outbox";
const IDENTIFIER = /^[a-z_][a-z0-9_]*$/;

export interface QueryResult {
  rows: Record<string, unknown>[];
  rowCount: number | null;
}

/** Najmniejszy interfejs klienta PostgreSQL; spełniają go `pg.Pool`, `pg.Client` i `pg.PoolClient`. */
export interface SqlExecutor {
  query(text: string, values?: unknown[]): Promise<QueryResult>;
}

export function checkSchema(schema: string): string {
  if (!IDENTIFIER.test(schema)) throw new Error(`niepoprawna nazwa schematu: ${schema}`);
  return schema;
}

export function accountLifecycleUpgradeSql(schema = SCHEMA): string {
  const s = checkSchema(schema);
  return `CREATE TABLE ${s}.account_lifecycle_runs (
  deletion_id uuid PRIMARY KEY,
  subject uuid NOT NULL,
  status text NOT NULL,
  counts jsonb NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  CONSTRAINT account_lifecycle_runs_status CHECK (status IN ('deleted', 'receipt_sent'))
);
`;
}

export function accountLifecycleDowngradeSql(schema = SCHEMA): string {
  return `DROP TABLE ${checkSchema(schema)}.account_lifecycle_runs;\n`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
