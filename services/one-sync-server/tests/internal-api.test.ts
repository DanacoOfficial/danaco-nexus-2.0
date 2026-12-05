// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/tests/internal-api.test.ts
// Responsibility:   Implements internal-api.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { randomUUID } from 'node:crypto';
import { eq } from 'drizzle-orm';
import { syncAccounts, syncEntities } from '../src/database/schema.js';
import { DataTypeId } from '../src/protocol/protocol.js';
import { SECRET, startTestApp, type TestApp } from './app.js';
import { SyncTestClient } from './sync-client.js';

let testApp: TestApp;
beforeAll(async () => {
  testApp = await startTestApp();
});
afterAll(async () => {
  await testApp.close();
});

const TYPES = [DataTypeId.NIGORI, DataTypeId.BOOKMARKS];

describe('wywołania wewnętrzne Nexusa', () => {
  async function accountWithData(): Promise<string> {
    const sub = randomUUID();
    const device = new SyncTestClient({
      app: testApp.app,
      token: await testApp.nexus.token({ sub }),
    });
    await device.getUpdates(TYPES);
    return sub;
  }

  const remove = (sub: string, secret?: string) =>
    testApp.app.inject({
      method: 'POST',
      url: `/internal/accounts/${sub}/delete`,
      headers: secret === undefined ? {} : { 'x-nexus-one-secret': secret },
    });

  it('usuwa dane Sync konta i jest idempotentne', async () => {
    const sub = await accountWithData();
    expect(
      (await testApp.db.select().from(syncEntities).where(eq(syncEntities.userId, sub))).length,
    ).toBeGreaterThan(0);
    expect((await remove(sub, SECRET)).statusCode).toBe(204);
    expect(
      await testApp.db.select().from(syncEntities).where(eq(syncEntities.userId, sub)),
    ).toEqual([]);
    expect(
      await testApp.db.select().from(syncAccounts).where(eq(syncAccounts.userId, sub)),
    ).toEqual([]);
    expect((await remove(sub, SECRET)).statusCode).toBe(204);
  });

  it('odrzuca brak i zły sekret oraz nieprawidłowy identyfikator', async () => {
    const sub = await accountWithData();
    expect((await remove(sub)).statusCode).toBe(403);
    expect((await remove(sub, 'zly-sekret')).statusCode).toBe(403);
    expect((await remove('konto-1', SECRET)).statusCode).toBe(400);
    expect(
      (await testApp.db.select().from(syncAccounts).where(eq(syncAccounts.userId, sub))).length,
    ).toBe(1);
  });
});

describe('sondy zdrowia', () => {
  it('zgłasza proces i bazę', async () => {
    expect((await testApp.app.inject({ method: 'GET', url: '/health/live' })).json()).toEqual({
      status: 'ok',
    });
    expect((await testApp.app.inject({ method: 'GET', url: '/health/ready' })).statusCode).toBe(
      200,
    );
  });

  it('zgłasza niedostępną bazę', async () => {
    const broken = await testApp.startVariant({
      DANACO_NEXUS_2_ONE_SYNC_DATABASE_URL: 'postgres://brak@127.0.0.1:1/brak',
    });
    expect((await broken.inject({ method: 'GET', url: '/health/ready' })).statusCode).toBe(503);
    await broken.close();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
