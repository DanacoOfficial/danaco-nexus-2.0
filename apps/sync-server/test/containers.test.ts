import { describe, expect, inject, it } from 'vitest';
import pg from 'pg';
import { Redis } from 'ioredis';

describe('środowisko testowe', () => {
  it('udostępnia PostgreSQL 17 i Redis 7', async () => {
    const client = new pg.Client({ connectionString: inject('postgresAdminUrl') });
    await client.connect();
    const { rows } = await client.query<{ server_version: string }>('SHOW server_version');
    await client.end();
    expect(rows[0]?.server_version).toMatch(/^17\./);
    const redis = new Redis(inject('redisUrl'));
    expect(await redis.ping()).toBe('PONG');
    await redis.quit();
  });
});
