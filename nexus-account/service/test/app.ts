import 'reflect-metadata';
import { inject } from 'vitest';
import type { NestFastifyApplication } from '@nestjs/platform-fastify';
import { loadConfig, type AppConfig } from '../src/config/config.js';
import { createLogger } from '../src/common/logger.js';
import { createApp } from '../src/bootstrap.js';
import { createTestDatabase } from './database.js';

export const TEST_KEY = Buffer.alloc(32, 7).toString('base64');

export function testConfig(overrides: Record<string, string> = {}): AppConfig {
  return loadConfig({
    NODE_ENV: 'test',
    NEXUS_REGION: 'eu-central',
    PUBLIC_URL: 'https://account.test',
    PORTAL_ORIGIN: 'https://account.test',
    DATABASE_URL: 'postgres://unused@localhost/unused',
    REDIS_URL: inject('redisUrl'),
    NEXUS_DATA_ENCRYPTION_KEYS: `k1:${TEST_KEY}`,
    SMTP_URL: inject('smtpUrl'),
    PWNED_PASSWORDS_URL: 'disabled',
    MAIL_FROM: 'Nexus <no-reply@nexus.test>',
    WEBAUTHN_RP_ID: 'account.test',
    WEBAUTHN_ORIGINS: 'https://account.test',
    CLOUD_INTERNAL_URL: 'http://cloud.test',
    LOG_LEVEL: 'fatal',
    ...overrides,
  });
}

export interface TestApp {
  app: NestFastifyApplication;
  config: AppConfig;
  close(): Promise<void>;
}

export async function startTestApp(overrides: Record<string, string> = {}): Promise<TestApp> {
  const databaseUrl = await createTestDatabase();
  const config = testConfig({ DATABASE_URL: databaseUrl, ...overrides });
  // TEST_LOG_LEVEL=error pokazuje błędy 500 podczas diagnozy testów.
  const app = await createApp(
    config,
    createLogger((process.env.TEST_LOG_LEVEL as AppConfig['LOG_LEVEL'] | undefined) ?? 'fatal'),
  );
  await app.init();
  await app.getHttpAdapter().getInstance().ready();
  return { app, config, close: () => app.close() };
}
