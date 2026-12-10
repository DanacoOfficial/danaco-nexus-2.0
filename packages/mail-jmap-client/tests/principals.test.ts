// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/principals.test.ts
// Responsibility:   Implements principals.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { PrincipalsApi } from '../src/principals.ts';
import { CAPABILITIES } from '../src/types.ts';
import { scriptedServer } from './test-support/server.ts';

const people = [
  { id: 'p1', type: 'individual', name: 'Anna Nowak', email: 'anna@example.com' },
  { id: 'p2', type: 'individual', name: 'Jan Kowalski', email: 'jan@example.com' },
];

function server() {
  // The stub does not resolve back-references; a query and the get that follows it travel in one request, so the get
  // reads the ids the query just answered.
  let queried: string[] = ['p1', 'p2'];
  return scriptedServer({
    'Principal/query': (args) => {
      const filter = args['filter'] as Record<string, string>;
      queried = filter['type'] === 'location' ? ['r1'] : filter['type'] === 'resource' ? ['r2'] : ['p1', 'p2'];
      return { ids: queried };
    },
    'Principal/get': (args) => {
      const ids = (args['ids'] as string[] | undefined) ?? (args['#ids'] ? queried : ['p1', 'p2']);
      const all = [
        ...people,
        { id: 'r1', type: 'location', name: 'Sala Gdańsk', email: 'gdansk@example.com' },
        { id: 'r2', type: 'resource', name: 'Projektor', email: 'projektor@example.com' },
      ];
      return { list: all.filter((entry) => ids.includes(entry.id)) };
    },
    'Principal/getAvailability': () => ({
      list: [{ utcStart: '2026-10-12T08:00:00Z', utcEnd: '2026-10-12T09:00:00Z', busyStatus: 'confirmed' }],
    }),
  });
}

describe('PrincipalsApi', () => {
  it('searches the directory of people by text', async () => {
    const scripted = server();
    const api = new PrincipalsApi(scripted.client, 'a1');
    expect((await api.directory('an')).map((entry) => entry.name)).toEqual(['Anna Nowak', 'Jan Kowalski']);
    expect(scripted.calls[0]?.args['filter']).toEqual({ text: 'an', type: 'individual' });
    await api.directory('');
    expect(
      scripted.calls.find((call, index) => index > 1 && call.name === 'Principal/query')?.args['filter'],
    ).toEqual({
      type: 'individual',
    });
  });

  it('lists rooms and equipment together in name order', async () => {
    const api = new PrincipalsApi(server().client, 'a1');
    expect((await api.resources('')).map((entry) => entry.name)).toEqual(['Projektor', 'Sala Gdańsk']);
    expect((await api.resources('sala')).length).toBe(2);
  });

  it('looks people up by id and by address', async () => {
    const api = new PrincipalsApi(server().client, 'a1');
    expect((await api.byIds(['p2']))[0]?.email).toBe('jan@example.com');
    expect(await api.byIds([])).toEqual([]);
    expect((await api.byEmail('anna@example.com'))?.id).toBe('p1');
    const none = new PrincipalsApi(
      scriptedServer({ 'Principal/query': () => ({ ids: [] }), 'Principal/get': () => ({ list: [] }) })
        .client,
      'a1',
    );
    expect(await none.byEmail('nikt@example.com')).toBeNull();
  });

  it('asks for the busy periods of a person with the availability capability', async () => {
    const scripted = server();
    const api = new PrincipalsApi(scripted.client, 'a1');
    const busy = await api.availability('p1', '2026-10-12T00:00:00Z', '2026-10-13T00:00:00Z');
    expect(busy).toEqual([
      { utcStart: '2026-10-12T08:00:00Z', utcEnd: '2026-10-12T09:00:00Z', busyStatus: 'confirmed' },
    ]);
    const call = scripted.calls.find((entry) => entry.name === 'Principal/getAvailability');
    expect(call?.using).toContain(CAPABILITIES.principalsAvailability);
    expect(call?.args).toMatchObject({ id: 'p1', showDetails: false });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
