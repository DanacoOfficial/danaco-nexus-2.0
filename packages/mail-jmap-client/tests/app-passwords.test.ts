// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/app-passwords.test.ts
// Responsibility:   Implements app-passwords.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { AppPasswordsApi, STALWART_CAPABILITY } from '../src/app-passwords.ts';
import { JmapClient } from '../src/client.ts';
import { CAPABILITIES } from '../src/types.ts';

const SESSION = {
  capabilities: { [CAPABILITIES.core]: {}, [CAPABILITIES.mail]: {}, [STALWART_CAPABILITY]: {} },
  accounts: {},
  primaryAccounts: { [CAPABILITIES.mail]: 'a1' },
  username: 'jan@example.com',
  apiUrl: 'https://mail.example.com/jmap/',
  downloadUrl: '',
  uploadUrl: '',
  eventSourceUrl: '',
  state: 's1',
};

function api(respond: (name: string, args: Record<string, unknown>) => Record<string, unknown>) {
  const calls: { name: string; args: Record<string, unknown>; using: string[] }[] = [];
  const fetchImpl = (input: RequestInfo | URL, init: RequestInit = {}) => {
    if (String(input).endsWith('/.well-known/jmap')) return Promise.resolve(Response.json(SESSION));
    const body = JSON.parse(init.body as string) as {
      using: string[];
      methodCalls: [string, Record<string, unknown>, string][];
    };
    return Promise.resolve(
      Response.json({
        sessionState: 's1',
        methodResponses: body.methodCalls.map(([name, args, id]) => {
          calls.push({ name, args, using: body.using });
          return [name, respond(name, args), id];
        }),
      }),
    );
  };
  const client = new JmapClient({
    sessionUrl: 'https://mail.example.com/.well-known/jmap',
    fetch: fetchImpl as typeof fetch,
  });
  return { open: () => AppPasswordsApi.open(client), calls };
}

describe('AppPasswordsApi', () => {
  it('lists, creates and revokes app passwords of the account', async () => {
    const { open, calls } = api((name, args) => {
      if (name === 'x:AppPassword/get')
        return {
          list: [{ id: 'p1', description: 'Thunderbird', createdAt: '2026-09-30T10:00:00Z' }, { id: 'p2' }],
        };
      if (args['create']) return { created: { new: { id: 'p3', secret: 'secret-once' } } };
      return { destroyed: ['p1'] };
    });
    const passwords = await open();
    expect(await passwords.list()).toEqual([
      { id: 'p1', description: 'Thunderbird', createdAt: '2026-09-30T10:00:00Z' },
      { id: 'p2', description: '', createdAt: null },
    ]);
    expect(await passwords.create(`  ${'Telefon '.repeat(20)}`)).toEqual({ id: 'p3', secret: 'secret-once' });
    await passwords.revoke('p1');
    expect(calls.map((call) => call.name)).toEqual([
      'x:AppPassword/get',
      'x:AppPassword/set',
      'x:AppPassword/set',
    ]);
    expect(calls[0]?.using).toContain(STALWART_CAPABILITY);
    expect(calls[0]?.args['accountId']).toBe('a1');
    const created = (calls[1]?.args['create'] as { new: { description: string } }).new;
    expect(created.description.length).toBe(100);
    expect(calls[2]?.args['destroy']).toEqual(['p1']);
  });

  it('reports refusals of the mail server', async () => {
    const refused = api((_name, args) =>
      args['create']
        ? { notCreated: { new: { type: 'forbidden' } } }
        : { notDestroyed: { p1: { type: 'notFound' } } },
    );
    const passwords = await refused.open();
    await expect(passwords.create('Telefon')).rejects.toThrow('did not create');
    await expect(passwords.revoke('p1')).rejects.toThrow('did not revoke');
    const empty = await api(() => ({ created: { new: { id: 'p9', secret: '' } } })).open();
    await expect(empty.create('x')).rejects.toThrow('did not create');
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
