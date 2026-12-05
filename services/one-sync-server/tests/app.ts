// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import 'reflect-metadata';
import { randomBytes } from 'node:crypto';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import type { NestFastifyApplication } from '@nestjs/platform-fastify';
import { createApp } from '../src/bootstrap.js';
import { createLogger } from '../src/common/logger.js';
import { loadConfig, type AppConfig } from '../src/config/config.js';
import { DATABASE, type Database } from '../src/database/database.module.js';
import { createTestDatabase } from './database.js';
import { FakeNexus, ISSUER } from './fake-nexus.js';

export const TEST_KEY = Buffer.alloc(32, 7).toString('base64');
/** Sekret wywołań wewnętrznych losowy w każdym procesie testów — żaden stały sekret nie trafia do repozytorium. */
export const SECRET = randomBytes(24).toString('hex');

export interface TestApp {
  app: NestFastifyApplication;
  db: Database;
  nexus: FakeNexus;
  config: AppConfig;
  /** Zmienne środowiska, z którymi uruchomiono aplikację. */
  env: Record<string, string>;
  secretDir: string;
  /** Kolejna aplikacja z tą samą bazą i atrapą Nexusa, ale zmienionymi zmiennymi środowiska. */
  startVariant(overrides: Record<string, string>): Promise<NestFastifyApplication>;
  close(): Promise<void>;
}

async function listen(env: Record<string, string>): Promise<NestFastifyApplication> {
  // TEST_LOG_LEVEL=error pokazuje błędy 500 podczas diagnozy testów.
  const app = await createApp(loadConfig(env), createLogger(process.env.TEST_LOG_LEVEL ?? 'fatal'));
  await app.init();
  await app.getHttpAdapter().getInstance().ready();
  return app;
}

/** Serwer Sync z własną bazą i atrapą dostawcy tokenów — wywołania przez `app.inject`. */
export async function startTestApp(): Promise<TestApp> {
  const nexus = await FakeNexus.start();
  const secretDir = mkdtempSync(join(tmpdir(), 'nexus-sync-'));
  writeFileSync(join(secretDir, 'secret'), `${SECRET}\n`);
  const env: Record<string, string> = {
    NODE_ENV: 'test',
    NEXUS_ONE_SYNC_DATABASE_URL: await createTestDatabase(),
    NEXUS_DATA_ENCRYPTION_KEYS: `k1:${TEST_KEY}`,
    NEXUS_ISSUER: ISSUER,
    NEXUS_JWKS_URL: `${nexus.baseUrl}/.well-known/jwks.json`,
    NEXUS_TOKEN_URL: `${nexus.baseUrl}/oauth/token`,
    NEXUS_USERINFO_URL: `${nexus.baseUrl}/oauth/userinfo`,
    NEXUS_REVOKE_URL: `${nexus.baseUrl}/oauth/revoke`,
    NEXUS_ONE_SYNC_SECRET_FILE: join(secretDir, 'secret'),
    LOG_LEVEL: 'fatal',
  };
  const app = await listen(env);
  return {
    app,
    db: app.get(DATABASE),
    nexus,
    config: loadConfig(env),
    env,
    secretDir,
    startVariant: (overrides) => listen({ ...env, ...overrides }),
    close: async () => {
      await app.close();
      await nexus.close();
    },
  };
}
