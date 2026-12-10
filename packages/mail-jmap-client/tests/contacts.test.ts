// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/contacts.test.ts
// Responsibility:   Implements contacts.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { JmapClient } from '../src/client.ts';
import { ContactsApi, contactName } from '../src/contacts.ts';
import { CAPABILITIES } from '../src/types.ts';

const SESSION = {
  capabilities: { [CAPABILITIES.core]: {}, [CAPABILITIES.contacts]: {} },
  accounts: {},
  primaryAccounts: { [CAPABILITIES.contacts]: 'a1' },
  username: 'jan@example.com',
  apiUrl: 'https://mail.example.com/jmap/',
  downloadUrl: '',
  uploadUrl: '',
  eventSourceUrl: '',
  state: 's1',
};

function api(methods: Record<string, (args: Record<string, unknown>) => Record<string, unknown>>) {
  const calls: [string, Record<string, unknown>][] = [];
  const fetchImpl = (input: RequestInfo | URL, init: RequestInit = {}) => {
    if (String(input).endsWith('/.well-known/jmap')) return Promise.resolve(Response.json(SESSION));
    const body = JSON.parse(init.body as string) as {
      using: string[];
      methodCalls: [string, Record<string, unknown>, string][];
    };
    expect(body.using).toContain(CAPABILITIES.contacts);
    return Promise.resolve(
      Response.json({
        sessionState: 's1',
        methodResponses: body.methodCalls.map(([name, args, id]) => {
          calls.push([name, args]);
          return [name, methods[name]!(args), id];
        }),
      }),
    );
  };
  const client = new JmapClient({
    sessionUrl: 'https://mail.example.com/.well-known/jmap',
    fetch: fetchImpl as typeof fetch,
  });
  return { open: () => ContactsApi.open(client), calls };
}

describe('ContactsApi', () => {
  it('lists address books and searches cards in one request', async () => {
    const server = api({
      'AddressBook/get': () => ({ list: [{ id: 'ab1', name: 'Osobiste', isDefault: true }] }),
      'ContactCard/query': () => ({ ids: ['c1'] }),
      'ContactCard/get': () => ({
        list: [
          { id: 'c2', addressBookIds: { ab1: true }, emails: { e: { address: 'zofia@example.com' } } },
          { id: 'c1', addressBookIds: { ab1: true }, name: { full: 'Anna' } },
          { id: 'c3', addressBookIds: { ab1: true }, name: { full: 'Bartek' } },
        ],
      }),
    });
    const contacts = await server.open();
    expect((await contacts.addressBooks())[0]?.name).toBe('Osobiste');
    expect((await contacts.search('ANN')).map((card) => card.id)).toEqual(['c1']);
    expect((await contacts.search('zof')).map((card) => card.id)).toEqual(['c2']);
    expect((await contacts.search('', 2)).map((card) => card.id)).toEqual(['c1', 'c3']);
    expect(server.calls.find(([name]) => name === 'ContactCard/query')?.[1]).toEqual({
      accountId: 'a1',
      filter: null,
      limit: 1000,
    });
  });

  it('creates, updates and removes cards and reports refusals', async () => {
    let refuse = false;
    const server = api({
      'ContactCard/set': (args) => {
        if (refuse)
          return {
            notCreated: { card: { type: 'invalidProperties' } },
            notUpdated: { c1: { type: 'notFound', description: 'gone' } },
            notDestroyed: { c1: { type: 'notFound' } },
          };
        if (args['create']) return { created: { card: { id: 'c9' } } };
        return { updated: { c1: null }, destroyed: ['c1'] };
      },
    });
    const contacts = await server.open();
    const card = { addressBookIds: { ab1: true as const }, name: { full: 'Ewa' } };
    expect(await contacts.save(card)).toBe('c9');
    expect(await contacts.save(card, 'c1')).toBe('c1');
    await contacts.remove('c1');
    refuse = true;
    await expect(contacts.save(card)).rejects.toThrow('invalidProperties');
    await expect(contacts.save(card, 'c1')).rejects.toThrow('gone');
    await expect(contacts.remove('c1')).rejects.toThrow('notFound');
  });

  it('names a card by its full name or first address', () => {
    expect(contactName({ name: { full: 'Anna Nowak' } })).toBe('Anna Nowak');
    expect(contactName({ emails: { e: { address: 'anna@example.com' } } })).toBe('anna@example.com');
    expect(contactName({})).toBe('');
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
