import { drizzle } from 'drizzle-orm/node-postgres';
import { migrate } from 'drizzle-orm/node-postgres/migrator';
import { fileURLToPath } from 'node:url';
import pg from 'pg';

export const MIGRATIONS_FOLDER = fileURLToPath(new URL('../../drizzle', import.meta.url));
/** Tryb Sync Nexus One: same tabele Sync, bez kont (identyfikator konta to `sub` Danaco Nexus, ADR-0042). */
export const SYNC_MIGRATIONS_FOLDER = fileURLToPath(new URL('../../drizzle-sync', import.meta.url));

/** Migracje SQL z katalogu drizzle/ (generowane `pnpm db:generate`, przeglądane w PR). */
export async function runMigrations(
  databaseUrl: string,
  migrationsFolder = MIGRATIONS_FOLDER,
): Promise<void> {
  const pool = new pg.Pool({ connectionString: databaseUrl, max: 1 });
  try {
    await migrate(drizzle(pool), { migrationsFolder });
  } finally {
    await pool.end();
  }
}
