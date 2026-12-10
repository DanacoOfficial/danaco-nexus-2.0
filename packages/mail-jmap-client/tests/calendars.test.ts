// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/calendars.test.ts
// Responsibility:   Implements calendars.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { JmapClient } from '../src/client.ts';
import { CalendarApi } from '../src/calendars.ts';
import { CAPABILITIES } from '../src/types.ts';

const SESSION = {
  capabilities: { [CAPABILITIES.core]: {}, [CAPABILITIES.calendars]: {} },
  accounts: {},
  primaryAccounts: { [CAPABILITIES.calendars]: 'a1' },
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
    expect(body.using).toContain(CAPABILITIES.calendars);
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
  return { open: () => CalendarApi.open(client), calls };
}

describe('CalendarApi', () => {
  it('lists calendars and queries a range with expanded recurrences', async () => {
    const server = api({
      'Calendar/get': () => ({ list: [{ id: 'cal1', name: 'Praca' }] }),
      'CalendarEvent/query': () => ({ ids: ['ev1'] }),
      'CalendarEvent/get': () => ({
        list: [{ id: 'ev1', calendarIds: { cal1: true }, title: 'Stand-up', start: '2026-10-01T09:00:00' }],
      }),
    });
    const calendar = await server.open();
    expect((await calendar.calendars())[0]?.name).toBe('Praca');
    expect((await calendar.events('2026-10-01T00:00:00Z', '2026-10-08T00:00:00Z'))[0]?.title).toBe(
      'Stand-up',
    );
    await calendar.events('a', 'b', 'cal1');
    const filters = server.calls
      .filter(([name]) => name === 'CalendarEvent/query')
      .map(([, args]) => args['filter']);
    expect(filters).toEqual([
      { after: '2026-10-01T00:00:00Z', before: '2026-10-08T00:00:00Z' },
      { after: 'a', before: 'b', inCalendar: 'cal1' },
    ]);
  });

  it('creates, updates and removes events and reports refusals', async () => {
    let refuse = false;
    const server = api({
      'CalendarEvent/set': (args) => {
        if (refuse)
          return {
            notCreated: { event: { type: 'invalidProperties' } },
            notUpdated: { ev1: { type: 'notFound', description: 'gone' } },
            notDestroyed: { ev1: { type: 'notFound' } },
          };
        if (args['create']) return { created: { event: { id: 'ev9' } } };
        return { updated: { ev1: null }, destroyed: ['ev1'] };
      },
    });
    const calendar = await server.open();
    const event = {
      calendarIds: { cal1: true as const },
      title: 'Plan',
      start: '2026-10-01T10:00:00',
      duration: 'PT1H',
    };
    expect(await calendar.save(event)).toBe('ev9');
    expect(await calendar.save(event, 'ev1')).toBe('ev1');
    await calendar.save(event, undefined, true);
    const sets = server.calls.filter(([name]) => name === 'CalendarEvent/set').map(([, args]) => args);
    expect(sets[0]).not.toHaveProperty('sendSchedulingMessages');
    expect(sets[2]).toMatchObject({ sendSchedulingMessages: true, create: { event } });
    await calendar.remove('ev1');
    await calendar.update('ev1', { progress: 'completed' });
    await calendar.respond('ev1', 'guest', 'accepted');
    expect(server.calls.at(-1)?.[1]).toEqual({
      accountId: 'a1',
      sendSchedulingMessages: true,
      update: { ev1: { 'participants/guest/participationStatus': 'accepted' } },
    });
    refuse = true;
    await expect(calendar.respond('ev1', 'guest', 'declined')).rejects.toThrow('gone');
    await expect(calendar.update('ev1', { title: 'x' })).rejects.toThrow('gone');
    await expect(calendar.save(event)).rejects.toThrow('invalidProperties');
    await expect(calendar.save(event, 'ev1')).rejects.toThrow('gone');
    await expect(calendar.remove('ev1')).rejects.toThrow('notFound');
  });

  it('lists tasks, open ones first and by due date', async () => {
    const server = api({
      'CalendarEvent/query': () => ({ ids: ['e', 't1', 't2', 't3', 't4'] }),
      'CalendarEvent/get': () => ({
        list: [
          { id: 'e', '@type': 'Event', calendarIds: {}, title: 'Spotkanie', start: '2026-10-01T09:00:00' },
          {
            id: 't1',
            '@type': 'Task',
            calendarIds: {},
            title: 'Zrobione',
            due: '2026-10-01T09:00:00',
            progress: 'completed',
          },
          { id: 't2', '@type': 'Task', calendarIds: {}, title: 'Bez terminu' },
          { id: 't3', '@type': 'Task', calendarIds: {}, title: 'Później', due: '2026-10-09T09:00:00' },
          {
            id: 't4',
            '@type': 'Task',
            calendarIds: {},
            title: 'Wcześniej',
            due: '2026-10-02T09:00:00',
            progress: 'needs-action',
          },
        ],
      }),
    });
    const calendar = await server.open();
    expect((await calendar.tasks()).map((task) => task.id)).toEqual(['t4', 't3', 't2', 't1']);
    expect(server.calls.find(([name]) => name === 'CalendarEvent/query')?.[1]).toEqual({
      accountId: 'a1',
      filter: null,
      limit: 1000,
    });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
