import 'reflect-metadata';
import { createLogger } from './common/logger.js';
import { SYNC_MIGRATIONS_FOLDER, runMigrations } from './database/migrate.js';
import { loadSyncConfig } from './nexus-sync/config.js';
import { createSyncApp } from './nexus-sync/sync-bootstrap.js';

// Serwer Sync Nexus One (ADR-0042) — jednostka systemd `nexus-one-sync*` na danaco-nexus.
const config = loadSyncConfig(process.env);
const logger = createLogger(config.LOG_LEVEL);
await runMigrations(config.DATABASE_URL, SYNC_MIGRATIONS_FOLDER);
const app = await createSyncApp(config, logger);
await app.listen({ port: config.PORT, host: config.HOST });
logger.info({ port: config.PORT, issuer: config.NEXUS_ISSUER }, 'nexus-one-sync uruchomiony');

for (const signal of ['SIGTERM', 'SIGINT'] as const) {
  process.once(signal, () => {
    void (async () => {
      await app.close();
      process.exit(0);
    })();
  });
}
