// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/main.ts
// Responsibility:   Implements main.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import 'reflect-metadata';
import { fileURLToPath } from 'node:url';
import { createLogger } from './common/logger.js';
import { loadConfig } from './config/config.js';
import { createApp } from './bootstrap.js';
import { runMigrations } from './database/migrate.js';

// Serwer Sync Nexus One (ADR-0042).
const config = loadConfig(process.env);
const logger = createLogger(config.LOG_LEVEL);
// Artefakt zawiera migracje w katalogu drizzle/ obok dist/; w repozytorium wskazuje je zmienna środowiska.
const migrationsFolder =
  process.env['DANACO_NEXUS_2_ONE_SYNC_MIGRATIONS_DIR'] ??
  fileURLToPath(new URL('../drizzle', import.meta.url));
await runMigrations(config.DATABASE_URL, migrationsFolder);
const app = await createApp(config, logger);
await app.listen({ port: config.PORT, host: config.HOST });
logger.info({ port: config.PORT, issuer: config.DANACO_NEXUS_2_ISSUER }, 'serwer Sync uruchomiony');

for (const signal of ['SIGTERM', 'SIGINT'] as const) {
  process.once(signal, () => {
    void (async () => {
      await app.close();
      process.exit(0);
    })();
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
