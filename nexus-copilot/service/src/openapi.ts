import 'reflect-metadata';
import { writeFile } from 'node:fs/promises';
import { createLogger } from './common/logger.js';
import { createApp } from './bootstrap.js';
import { loadConfig } from './config/config.js';
import { buildOpenApiDocument } from './openapi-document.js';

// Generowanie kontraktu bez infrastruktury: konfiguracja z wartości tylko do budowy dokumentu (połączenia są leniwe).
const config = loadConfig({
  NEXUS_REGION: 'build',
  PUBLIC_URL: 'https://assistant.nexus-one.danaco.pl',
  DATABASE_URL: 'postgres://build@localhost/build',
  ACCOUNT_ISSUER: 'https://account.nexus-one.danaco.pl',
  ACCOUNT_JWKS_URL: 'https://account.nexus-one.danaco.pl/.well-known/jwks.json',
  ACCOUNT_INTERNAL_URL: 'http://nexus-account:8080',
  NEXUS_DATA_ENCRYPTION_KEYS: `build:${Buffer.alloc(32).toString('base64')}`,
  ASSISTANT_DEFAULT_MODEL: 'anthropic:claude-sonnet-5-5',
  LOG_LEVEL: 'error',
});
const app = await createApp(config, createLogger('error'));
await app.init();
const target = process.argv[2] ?? 'openapi.json';
await writeFile(target, `${JSON.stringify(buildOpenApiDocument(app), null, 2)}\n`);
await app.close();
process.stdout.write(`OpenAPI: ${target}\n`);
