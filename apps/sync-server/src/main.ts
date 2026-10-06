import 'reflect-metadata';
import { createLogger } from './common/logger.js';
import { loadConfig } from './config/config.js';
import { createApp } from './bootstrap.js';
import { runMigrations } from './database/migrate.js';

// Serwer Sync Nexus One (ADR-0042) — jednostka systemd `danaco-nexus-one-sync*`.
const config = loadConfig(process.env);
const logger = createLogger(config.LOG_LEVEL);
await runMigrations(config.DATABASE_URL);
const app = await createApp(config, logger);
await app.listen({ port: config.PORT, host: config.HOST });
logger.info({ port: config.PORT, issuer: config.NEXUS_ISSUER }, 'serwer Sync uruchomiony');

for (const signal of ['SIGTERM', 'SIGINT'] as const) {
  process.once(signal, () => {
    void (async () => {
      await app.close();
      process.exit(0);
    })();
  });
}
