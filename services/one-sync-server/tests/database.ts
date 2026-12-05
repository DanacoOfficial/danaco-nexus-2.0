// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/tests/database.ts
// Responsibility:   Implements database.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { inject } from 'vitest';
import pg from 'pg';
import { randomBytes } from 'node:crypto';
import { runMigrations } from '../src/database/migrate.js';

/** Nowa, zmigrowana baza dla pliku testów — pliki testów działają równolegle bez wspólnego stanu. */
export async function createTestDatabase(): Promise<string> {
  const adminUrl = new URL(inject('postgresAdminUrl'));
  const name = `test_${randomBytes(6).toString('hex')}`;
  const admin = new pg.Client({ connectionString: adminUrl.toString() });
  await admin.connect();
  await admin.query(`CREATE DATABASE ${name}`);
  await admin.end();
  adminUrl.pathname = `/${name}`;
  await runMigrations(adminUrl.toString());
  return adminUrl.toString();
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
