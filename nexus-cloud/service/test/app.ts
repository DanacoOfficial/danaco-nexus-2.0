import 'reflect-metadata';
import { inject } from 'vitest';
import pg from 'pg';
import { randomBytes } from 'node:crypto';
import type { NestFastifyApplication } from '@nestjs/platform-fastify';
import { CreateBucketCommand, S3Client } from '@aws-sdk/client-s3';
import { loadConfig, type AppConfig } from '../src/config/config.js';
import { createLogger } from '../src/common/logger.js';
import { createApp } from '../src/bootstrap.js';
import { runMigrations } from '../src/database/migrate.js';
import { AccountStub } from './account-stub.js';
import { MINIO_PASSWORD, MINIO_USER } from './global-setup.js';

/** Minimalny rozmiar części S3 (poza ostatnią) — testy uploadu wieloczęściowego używają go wprost. */
export const PART_SIZE = 5 * 1024 * 1024;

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

export function s3Client(): S3Client {
  return new S3Client({
    endpoint: inject('s3Endpoint'),
    region: 'us-east-1',
    forcePathStyle: true,
    credentials: { accessKeyId: MINIO_USER, secretAccessKey: MINIO_PASSWORD },
  });
}

export interface TestApp {
  app: NestFastifyApplication;
  config: AppConfig;
  account: AccountStub;
  request(
    method: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE',
    url: string,
    options?: {
      token?: string;
      body?: unknown;
      raw?: Buffer;
      contentType?: string;
      headers?: Record<string, string>;
    },
  ): ReturnType<NestFastifyApplication['inject']>;
  close(): Promise<void>;
}

export async function startTestApp(overrides: Record<string, string> = {}): Promise<TestApp> {
  const account = new AccountStub();
  await account.start();
  const bucket = `test-${randomBytes(6).toString('hex')}`;
  const s3 = s3Client();
  await s3.send(new CreateBucketCommand({ Bucket: bucket }));
  s3.destroy();
  const config = loadConfig({
    NODE_ENV: 'test',
    NEXUS_REGION: 'eu-central',
    PUBLIC_URL: 'https://cloud.test',
    DATABASE_URL: await createTestDatabase(),
    ACCOUNT_ISSUER: account.issuer,
    ACCOUNT_JWKS_URL: `${account.issuer}/.well-known/jwks.json`,
    ACCOUNT_INTERNAL_URL: account.issuer,
    S3_ENDPOINT: inject('s3Endpoint'),
    S3_BUCKET: bucket,
    S3_ACCESS_KEY_ID: MINIO_USER,
    S3_SECRET_ACCESS_KEY: MINIO_PASSWORD,
    S3_FORCE_PATH_STYLE: 'true',
    CLAMAV_HOST: inject('clamavHost'),
    CLAMAV_PORT: String(inject('clamavPort')),
    UPLOAD_PART_SIZE: String(PART_SIZE),
    LOG_LEVEL: 'fatal',
    ...overrides,
  });
  const app = await createApp(
    config,
    createLogger((process.env.TEST_LOG_LEVEL as AppConfig['LOG_LEVEL'] | undefined) ?? 'fatal'),
  );
  await app.init();
  await app.getHttpAdapter().getInstance().ready();
  return {
    app,
    config,
    account,
    request(method, url, options = {}) {
      const headers: Record<string, string> = { ...options.headers };
      if (options.token !== undefined) headers.authorization = `Bearer ${options.token}`;
      if (options.raw !== undefined)
        headers['content-type'] = options.contentType ?? 'application/octet-stream';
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
      await account.stop();
    },
  };
}

/** Pełny upload przez API: utworzenie, części w kolejności odwrotnej (sprawdza dowolność kolejności), zakończenie. */
export async function uploadFile(
  test: TestApp,
  token: string,
  content: Buffer,
  options: {
    name?: string;
    parentId?: string | null;
    targetNodeId?: string;
    contentType?: string;
  } = {},
) {
  const created = await test.request('POST', '/v1/uploads', {
    token,
    body: {
      name: options.name ?? `plik-${randomBytes(4).toString('hex')}.bin`,
      parentId: options.parentId ?? null,
      size: content.length,
      contentType: options.contentType ?? 'application/octet-stream',
      ...(options.targetNodeId === undefined ? {} : { targetNodeId: options.targetNodeId }),
    },
  });
  if (created.statusCode !== 201) return created;
  const upload = created.json<{ id: string; partCount: number; partSize: number }>();
  for (let part = upload.partCount; part >= 1; part -= 1) {
    const chunk = content.subarray((part - 1) * upload.partSize, part * upload.partSize);
    const response = await test.request('PUT', `/v1/uploads/${upload.id}/parts/${part}`, {
      token,
      raw: chunk,
    });
    if (response.statusCode !== 200) return response;
  }
  return test.request('POST', `/v1/uploads/${upload.id}/complete`, { token });
}

export const EICAR = Buffer.from(
  'X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*',
  'latin1',
);
