// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/tests/auth.test.ts
// Responsibility:   Implements auth.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { randomUUID } from 'node:crypto';
import { CommitResponseType, DataTypeId } from '../src/protocol/protocol.js';
import { startTestApp, type TestApp } from './app.js';
import type { TokenOptions } from './fake-nexus.js';
import { SyncTestClient, bookmarkSpecifics, lengthField } from './sync-client.js';

let testApp: TestApp;
let nexus: TestApp['nexus'];
beforeAll(async () => {
  testApp = await startTestApp();
  nexus = testApp.nexus;
});
afterAll(async () => {
  await testApp.close();
});

const TYPES = [DataTypeId.NIGORI, DataTypeId.BOOKMARKS];

describe('serwer Sync na tokenach Nexus Home', () => {
  it('synchronizuje zakładkę między dwoma urządzeniami jednego konta Nexusa', async () => {
    const sub = randomUUID();
    const deviceA = new SyncTestClient({ app: testApp.app, token: await nexus.token({ sub }) });
    const initial = await deviceA.getUpdates(TYPES);
    const bookmarkBar = initial.get_updates?.entries.find(
      (entry) => entry.server_defined_unique_tag === 'bookmark_bar',
    );
    const committed = await deviceA.commit([
      {
        id_string: randomUUID(),
        parent_id_string: bookmarkBar?.id_string ?? '',
        version: 0,
        name: 'Nexus',
        specifics: bookmarkSpecifics('Nexus', 'https://danaco-nexus.pl/'),
        unique_position: lengthField(1, 'pos-1'),
        client_tag_hash: 'nexus-tag',
      },
    ]);
    expect(committed.commit?.entryResponse[0]?.response_type).toBe(CommitResponseType.SUCCESS);

    // Drugie urządzenie używa tokenu z dwoma odbiorcami (bez `resource`) i tym samym `sub`.
    const deviceB = new SyncTestClient({
      app: testApp.app,
      token: await nexus.token({ sub, audience: ['nexus-api', 'nexus-one-sync'] }),
    });
    const updates = await deviceB.getUpdates(TYPES);
    expect(updates.get_updates?.entries.some((entry) => entry.name === 'Nexus')).toBe(true);
    expect(updates.client_command?.set_sync_poll_interval).toBe(120);
  });

  it('przyjmuje schemat `OAuth` klienta Chromium', async () => {
    const response = await testApp.app.inject({
      method: 'POST',
      url: '/v1/sync/command/',
      headers: {
        authorization: `OAuth ${await nexus.token()}`,
        'content-type': 'application/octet-stream',
      },
      payload: Buffer.alloc(0),
    });
    expect(response.statusCode).toBe(400);
  });

  it.each([
    ['bez nagłówka', undefined],
    ['inny wystawca', { issuer: 'https://inny.test' }],
    ['inny odbiorca', { audience: 'nexus-api' }],
    ['typ JWT zamiast at+jwt', { typ: 'JWT' }],
    ['wygasły', { expiresIn: '-1m' }],
    ['podpis innym kluczem', { key: 'other' }],
    ['sub nie jest UUID', { sub: 'konto-1' }],
  ])('odrzuca token: %s', async (_name, options) => {
    const headers: Record<string, string> = { 'content-type': 'application/octet-stream' };
    if (options !== undefined) {
      const { key, ...rest } = options as TokenOptions & { key?: string };
      headers['authorization'] =
        `Bearer ${await nexus.token({ ...rest, ...(key === 'other' ? { key: nexus.otherKey } : {}) })}`;
    }
    const response = await testApp.app.inject({
      method: 'POST',
      url: '/v1/sync/command',
      headers,
      payload: Buffer.alloc(0),
    });
    expect(response.statusCode).toBe(401);
    expect(response.json()).toMatchObject({ code: 'invalid_token' });
  });

  it.each([
    ['inny zakres', 'openid nexus.assistant'],
    ['brak zakresu', null],
  ])('wymaga zakresu nexus.sync: %s', async (_name, scope) => {
    const signed = scope === null ? await nexus.tokenWithoutScope() : await nexus.token({ scope });
    const response = await testApp.app.inject({
      method: 'POST',
      url: '/v1/sync/command',
      headers: {
        authorization: `Bearer ${signed}`,
        'content-type': 'application/octet-stream',
        'x-request-id': 'zadanie-12345678',
      },
      payload: Buffer.alloc(0),
    });
    expect(response.statusCode).toBe(403);
    expect(response.json()).toMatchObject({ code: 'insufficient_scope' });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
