import 'reflect-metadata';
import { loadConfig } from './config/config.js';
import { createLogger } from './common/logger.js';
import { startTelemetry } from './telemetry.js';
import { runMigrations } from './database/migrate.js';
import { createApp } from './bootstrap.js';

const config = loadConfig(process.env);
const logger = createLogger(config.LOG_LEVEL);
const telemetry = startTelemetry(config);
await runMigrations(config.DATABASE_URL);
const app = await createApp(config, logger);
await app.listen({ port: config.PORT, host: '0.0.0.0' });
logger.info({ port: config.PORT, region: config.NEXUS_REGION }, 'nexus-assistant uruchomiony');

for (const signal of ['SIGTERM', 'SIGINT'] as const) {
  process.once(signal, () => {
    void (async () => {
      await app.close();
      await telemetry?.shutdown();
      process.exit(0);
    })();
  });
}
