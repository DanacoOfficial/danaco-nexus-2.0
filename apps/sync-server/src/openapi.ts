import 'reflect-metadata';
import { writeFile } from 'node:fs/promises';
import { createLogger } from './common/logger.js';
import { createApp } from './bootstrap.js';
import { loadConfig } from './config/config.js';
import { buildOpenApiDocument } from './openapi-document.js';

// Generowanie kontraktu bez infrastruktury: konfiguracja z wartości tylko do budowy dokumentu (połączenia są leniwe).
const config = loadConfig({
  NEXUS_REGION: 'build',
  PUBLIC_URL: 'https://account.nexus-one.danaco.pl',
  PORTAL_ORIGIN: 'https://account.nexus-one.danaco.pl',
  DATABASE_URL: 'postgres://build@localhost/build',
  REDIS_URL: 'redis://localhost:6379',
  NEXUS_DATA_ENCRYPTION_KEYS: `build:${Buffer.alloc(32).toString('base64')}`,
  SMTP_URL: 'smtp://localhost:25',
  MAIL_FROM: 'Nexus <no-reply@nexus-one.danaco.pl>',
  WEBAUTHN_RP_ID: 'nexus-one.danaco.pl',
  WEBAUTHN_ORIGINS: 'https://account.nexus-one.danaco.pl',
  CLOUD_INTERNAL_URL: 'http://nexus-cloud:8080',
  LOG_LEVEL: 'error',
});
const app = await createApp(config, createLogger('error'));
await app.init();
const target = process.argv[2] ?? 'openapi.json';
await writeFile(target, `${JSON.stringify(buildOpenApiDocument(app), null, 2)}\n`);
await app.close();
process.stdout.write(`OpenAPI: ${target}\n`);
