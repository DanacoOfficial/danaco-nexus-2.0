// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/tests/config.test.ts
// Responsibility:   Implements config.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { beforeAll, describe, expect, it } from 'vitest';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { ConfigError, loadConfig } from '../src/config/config.js';
import { MemoryRateLimiter, RATE_LIMITS } from '../src/common/rate-limiter.js';
import { SECRET, TEST_KEY } from './app.js';

let secretDir: string;
let env: Record<string, string>;

beforeAll(() => {
  secretDir = mkdtempSync(join(tmpdir(), 'nexus-sync-config-'));
  writeFileSync(join(secretDir, 'secret'), `${SECRET}\n`);
  env = {
    NODE_ENV: 'test',
    DANACO_NEXUS_2_ONE_SYNC_DATABASE_URL: 'postgres://app@localhost/sync',
    DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS: `k1:${TEST_KEY}`,
    DANACO_NEXUS_2_ISSUER: 'https://nexus.test',
    DANACO_NEXUS_2_ONE_SYNC_SECRET_FILE: join(secretDir, 'secret'),
  };
});

describe('konfiguracja serwera Sync', () => {
  it('wylicza adresy dostawcy z wystawcy, czyta sekret bez końca wiersza i ustawia wartości domyślne', () => {
    const config = loadConfig(env);
    expect(config.DANACO_NEXUS_2_JWKS_URL).toBe('https://nexus.test/.well-known/jwks.json');
    expect(config.DANACO_NEXUS_2_TOKEN_URL).toBe('https://nexus.test/oauth/token');
    expect(config.DANACO_NEXUS_2_USERINFO_URL).toBe('https://nexus.test/oauth/userinfo');
    expect(config.DANACO_NEXUS_2_REVOKE_URL).toBe('https://nexus.test/oauth/revoke');
    expect(config.DANACO_NEXUS_2_CLIENT_ID).toBe('nexus-one-desktop');
    expect(config.DANACO_NEXUS_2_ONE_SYNC_SECRET).toBe(SECRET);
    expect(config.HOST).toBe('127.0.0.1');
    expect(config.PORT).toBe(8080);
    expect(config.SYNC_POLL_INTERVAL_SECONDS).toBe(120);
    expect(config.DATABASE_URL).toBe(env['DANACO_NEXUS_2_ONE_SYNC_DATABASE_URL']);
    expect(config.DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS[0]?.id).toBe('k1');
  });

  it('przyjmuje jawne adresy dostawcy', () => {
    const config = loadConfig({ ...env, DANACO_NEXUS_2_JWKS_URL: 'http://127.0.0.1:1/jwks' });
    expect(config.DANACO_NEXUS_2_JWKS_URL).toBe('http://127.0.0.1:1/jwks');
  });

  it('zatrzymuje start przy złej konfiguracji', () => {
    expect(() => loadConfig({})).toThrow(ConfigError);
    expect(() => loadConfig({ ...env, DANACO_NEXUS_2_ISSUER: 'nie-adres' })).toThrow(ConfigError);
    expect(() => loadConfig({ ...env, PORT: '70000' })).toThrow('PORT');
    expect(() => loadConfig({ ...env, DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS: 'k1:krotki' })).toThrow(
      'DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS: format',
    );
    expect(() => loadConfig({ ...env, DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS: `Zły kid:${TEST_KEY}` })).toThrow(
      'format',
    );
    expect(() =>
      loadConfig({ ...env, DANACO_NEXUS_2_ONE_SYNC_SECRET_FILE: join(secretDir, 'brak') }),
    ).toThrow(/nie można odczytać/);
    writeFileSync(join(secretDir, 'short'), 'krotki');
    expect(() =>
      loadConfig({ ...env, DANACO_NEXUS_2_ONE_SYNC_SECRET_FILE: join(secretDir, 'short') }),
    ).toThrow(/krótszy niż 32/);
  });
});

describe('limit zapytań w pamięci', () => {
  it('odrzuca nadmiar w oknie i przepuszcza po jego upływie', async () => {
    let now = 1_000_000;
    const limiter = new MemoryRateLimiter(() => now);
    const rule = { ...RATE_LIMITS.sync, limit: 2, windowSeconds: 60 };
    await limiter.consume(rule, 'a');
    now += 10_000;
    await limiter.consume(rule, 'a');
    await expect(limiter.consume(rule, 'a')).rejects.toMatchObject({
      status: 429,
      extensions: { retryAfter: 50 },
    });
    await limiter.consume(rule, 'b');
    now += 51_000;
    await expect(limiter.consume(rule, 'a')).resolves.toBeUndefined();
  });

  it('używa zegara systemowego, gdy nie podano innego', async () => {
    await expect(
      new MemoryRateLimiter().consume({ name: 'x', limit: 1, windowSeconds: 1 }, 's'),
    ).resolves.toBeUndefined();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
