// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/sharing.test.ts
// Responsibility:   Implements sharing.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { DELEGATE_RIGHTS, SharingApi, SharingUnavailableError } from '../src/sharing.ts';
import { CAPABILITIES } from '../src/types.ts';
import { scriptedServer, session } from './test-support/server.ts';

function sharedServer(notUpdated: Record<string, { type: string }> | null = null) {
  let found: string[] = [];
  return scriptedServer(
    {
    'Principal/query': (args) => {
      found = (args['filter'] as { email: string }).email === 'anna@example.com' ? ['p1'] : [];
      return { ids: found };
    },
    'Principal/get': (args) => {
      const ids = (args['ids'] as string[] | undefined) ?? found;
      return {
        list: ids.map((id) => ({
          id,
          name: id === 'p1' ? 'Anna' : 'Ola',
          email: id === 'p1' ? 'anna@example.com' : 'ola@example.com',
        })),
      };
    },
    'Mailbox/get': () => ({
      list: [
        { id: 'inbox', shareWith: { p1: DELEGATE_RIGHTS['read-send'], p2: DELEGATE_RIGHTS.read } },
        { id: 'sent', shareWith: { p1: DELEGATE_RIGHTS.read } },
        { id: 'empty', shareWith: null },
      ],
    }),
    'Mailbox/set': () => ({ updated: { inbox: null }, notUpdated }),
    },
    { session: session({ [CAPABILITIES.principals]: {}, [CAPABILITIES.share]: {} }) },
  );
}

describe('delegation through JMAP Sharing', () => {
  it('reports a server without Principals instead of sending an unsupported request', async () => {
    const plain = scriptedServer({}).client;
    await expect(new SharingApi(plain, 'a1').delegates()).rejects.toBeInstanceOf(SharingUnavailableError);
  });

  it('finds a person by address, or nobody', async () => {
    const api = new SharingApi(sharedServer().client, 'a1');
    expect(await api.findPrincipal('anna@example.com')).toEqual({
      id: 'p1',
      name: 'Anna',
      email: 'anna@example.com',
    });
    expect(await api.findPrincipal('nikt@example.com')).toBeNull();
  });

  it('lists who has access and whether they may send', async () => {
    const api = new SharingApi(sharedServer().client, 'a1');
    expect(await api.delegates()).toEqual([
      { id: 'p1', name: 'Anna', email: 'anna@example.com', access: 'read-send' },
      { id: 'p2', name: 'Ola', email: 'ola@example.com', access: 'read' },
    ]);
  });

  it('lists nobody when no folder is shared', async () => {
    const server = scriptedServer(
      { 'Mailbox/get': () => ({ list: [{ id: 'inbox', shareWith: null }] }) },
      { session: session({ [CAPABILITIES.principals]: {} }) },
    );
    expect(await new SharingApi(server.client, 'a1').delegates()).toEqual([]);
  });

  it('grants and withdraws access on every folder', async () => {
    const server = sharedServer();
    const api = new SharingApi(server.client, 'a1');
    expect(await api.share('p3', 'read')).toBe(3);
    expect(await api.share('p3', null)).toBe(3);
    const [grant, withdraw] = server.calls.filter((call) => call.name === 'Mailbox/set');
    expect(grant?.args['update']).toEqual({
      inbox: { 'shareWith/p3': DELEGATE_RIGHTS.read },
      sent: { 'shareWith/p3': DELEGATE_RIGHTS.read },
      empty: { 'shareWith/p3': DELEGATE_RIGHTS.read },
    });
    expect(withdraw?.args['update']).toMatchObject({ inbox: { 'shareWith/p3': null } });
    expect(grant?.using).toContain('urn:ietf:params:jmap:mail:share');
  });

  it('reports a refusal of the server and does nothing for a mailbox without folders', async () => {
    await expect(
      new SharingApi(sharedServer({ inbox: { type: 'forbidden' } }).client, 'a1').share('p3', 'read'),
    ).rejects.toThrow('forbidden');
    const none = scriptedServer(
      { 'Mailbox/get': () => ({ list: [] }) },
      { session: session({ [CAPABILITIES.principals]: {} }) },
    );
    expect(await new SharingApi(none.client, 'a1').share('p3', 'read')).toBe(0);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
