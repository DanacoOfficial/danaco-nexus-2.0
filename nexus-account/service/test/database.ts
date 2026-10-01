import { inject } from 'vitest';
import pg from 'pg';
import { randomBytes } from 'node:crypto';
import { runMigrations } from '../src/database/migrate.js';

/** Nowa, zmigrowana baza dla pliku testów — pliki testów działają równolegle bez wspólnego stanu. */
export async function createTestDatabase(migrationsFolder?: string): Promise<string> {
  const adminUrl = new URL(inject('postgresAdminUrl'));
  const name = `test_${randomBytes(6).toString('hex')}`;
  const admin = new pg.Client({ connectionString: adminUrl.toString() });
  await admin.connect();
  await admin.query(`CREATE DATABASE ${name}`);
  await admin.end();
  adminUrl.pathname = `/${name}`;
  await runMigrations(adminUrl.toString(), migrationsFolder);
  return adminUrl.toString();
}
