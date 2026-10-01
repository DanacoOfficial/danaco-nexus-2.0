import 'reflect-metadata';
import { inject } from 'vitest';
import pg from 'pg';
import { randomBytes } from 'node:crypto';
import type { AddressInfo } from 'node:net';
import type { NestFastifyApplication } from '@nestjs/platform-fastify';
import { loadConfig, type AppConfig } from '../src/config/config.js';
import { createLogger } from '../src/common/logger.js';
import { createApp } from '../src/bootstrap.js';
import { runMigrations } from '../src/database/migrate.js';
import { AccountStub } from './account-stub.js';
import { ProviderStub } from './provider-stub.js';

export const TEST_KEY = Buffer.alloc(32, 9).toString('base64');

async function createTestDatabase(): Promise<string> {
  const adminUrl = new URL(inject('postgresAdminUrl'));
  const name = `test_${randomBytes(6).toString('hex')}`;
  const admin = new pg.Client({ connectionString: adminUrl.toString() });
  await admin.connect();
  await admin.query(`CREATE DATABASE ${name}`);
  await admin.end();
  adminUrl.pathname = `/${name}`;
  await runMigrations(adminUrl.toString());
  return adminUrl.toString();
}

export interface Providers {
  openai: ProviderStub;
  anthropic: ProviderStub;
  gemini: ProviderStub;
  openrouter: ProviderStub;
  ollama: ProviderStub;
}

export interface TestApp {
  app: NestFastifyApplication;
  config: AppConfig;
  account: AccountStub;
  providers: Providers;
  /** Adres nasłuchującego serwera — testy strumieni z przerwaniem używają prawdziwego `fetch`. */
  url: string;
  request(
    method: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE',
    url: string,
    options?: { token?: string; body?: unknown; raw?: Buffer; contentType?: string },
  ): ReturnType<NestFastifyApplication['inject']>;
  close(): Promise<void>;
}

export async function startTestApp(overrides: Record<string, string> = {}): Promise<TestApp> {
  const account = new AccountStub();
  await account.start();
  const providers: Providers = {
    openai: new ProviderStub('openai'),
    anthropic: new ProviderStub('anthropic'),
    gemini: new ProviderStub('gemini'),
    openrouter: new ProviderStub('openai'),
    ollama: new ProviderStub('ollama'),
  };
  await Promise.all([
    providers.openai.start('/v1'),
    providers.anthropic.start(),
    providers.gemini.start(),
    providers.openrouter.start('/api/v1'),
    providers.ollama.start(),
  ]);
  const config = loadConfig({
    NODE_ENV: 'test',
    NEXUS_REGION: 'eu-central',
    PUBLIC_URL: 'https://assistant.test',
    DATABASE_URL: await createTestDatabase(),
    ACCOUNT_ISSUER: account.issuer,
    ACCOUNT_JWKS_URL: `${account.issuer}/.well-known/jwks.json`,
    ACCOUNT_INTERNAL_URL: account.issuer,
    NEXUS_DATA_ENCRYPTION_KEYS: `k1:${TEST_KEY}`,
    OPENAI_API_KEY: 'sk-server-openai',
    OPENAI_BASE_URL: providers.openai.baseUrl,
    ANTHROPIC_API_KEY: 'sk-server-anthropic',
    ANTHROPIC_BASE_URL: providers.anthropic.baseUrl,
    GEMINI_BASE_URL: providers.gemini.baseUrl,
    OPENROUTER_API_KEY: 'sk-server-openrouter',
    OPENROUTER_BASE_URL: providers.openrouter.baseUrl,
    OLLAMA_BASE_URL: providers.ollama.baseUrl,
    ASSISTANT_DEFAULT_MODEL: 'anthropic:claude-sonnet-5-5',
    ASSISTANT_FALLBACK_MODELS: 'openai:gpt-5.1,ollama:llama4',
    PROVIDER_TIMEOUT_MS: '1500',
    DOCUMENT_MAX_BYTES: String(64 * 1024),
    DOCUMENT_MAX_CHARS: '5000',
    LOG_LEVEL: 'fatal',
    ...overrides,
  });
  const app = await createApp(
    config,
    createLogger((process.env.TEST_LOG_LEVEL as AppConfig['LOG_LEVEL'] | undefined) ?? 'fatal'),
  );
  await app.listen({ port: 0, host: '127.0.0.1' });
  const address = app.getHttpServer().address() as AddressInfo;
  return {
    app,
    config,
    account,
    providers,
    url: `http://127.0.0.1:${address.port}`,
    request(method, url, options = {}) {
      const headers: Record<string, string> = {};
      if (options.token !== undefined) headers.authorization = `Bearer ${options.token}`;
      if (options.raw !== undefined) headers['content-type'] = options.contentType ?? 'text/plain';
      return app.inject({
        method,
        url,
        headers,
        ...(options.raw !== undefined
          ? { payload: options.raw }
          : options.body === undefined
            ? {}
            : { payload: options.body as Record<string, unknown> }),
      });
    },
    async close() {
      await app.close();
      await Promise.all([account.stop(), ...Object.values(providers).map((stub) => stub.stop())]);
    },
  };
}

export interface SseEvent {
  event: string;
  data: Record<string, unknown>;
}

/** Zdarzenia SSE z pełnej odpowiedzi (inject zbiera cały strumień). */
export function parseSse(payload: string): SseEvent[] {
  return payload
    .split('\n\n')
    .filter((block) => block.trim() !== '')
    .map((block) => {
      const lines = block.split('\n');
      const event = lines.find((line) => line.startsWith('event: '))?.slice(7) ?? 'message';
      const data = lines.find((line) => line.startsWith('data: '))?.slice(6) ?? '{}';
      return { event, data: JSON.parse(data) as Record<string, unknown> };
    });
}
