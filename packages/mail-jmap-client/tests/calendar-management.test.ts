// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/calendar-management.test.ts
// Responsibility:   Implements calendar-management.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { CalendarApi } from '../src/calendars.ts';
import { ContactsApi } from '../src/contacts.ts';
import { buildDraftObject } from './test-support/drafts.ts';
import { CAPABILITIES } from '../src/types.ts';
import { scriptedServer, session } from './test-support/server.ts';

const calendarSession = session({ [CAPABILITIES.calendars]: {}, [CAPABILITIES.contacts]: {} });
calendarSession.primaryAccounts[CAPABILITIES.calendars] = 'a1';
calendarSession.primaryAccounts[CAPABILITIES.contacts] = 'a1';

function calendars(methods: Parameters<typeof scriptedServer>[0]) {
  const server = scriptedServer(methods, { session: calendarSession });
  return { server, api: new CalendarApi(server.client, 'a1') };
}

describe('calendar management', () => {
  it('creates, changes, shares and removes calendars', async () => {
    const { server, api } = calendars({
      'Calendar/set': (args) =>
        args['create']
          ? { created: { calendar: { id: 'c9' } } }
          : { updated: { c1: null }, destroyed: ['c1'] },
    });
    expect(await api.createCalendar({ name: 'Projekt', color: '#2060c0' })).toBe('c9');
    await api.updateCalendar('c1', { isVisible: false });
    await api.shareCalendar('c1', 'p1', { mayReadItems: true });
    await api.shareCalendar('c1', 'p1', null);
    await api.removeCalendar('c1');
    await api.removeCalendar('c1', false);
    const sets = server.calls.filter((call) => call.name === 'Calendar/set').map((call) => call.args);
    expect(sets[0]?.['create']).toEqual({ calendar: { name: 'Projekt', color: '#2060c0' } });
    expect(sets[2]?.['update']).toEqual({ c1: { 'shareWith/p1': { mayReadItems: true } } });
    expect(sets[3]?.['update']).toEqual({ c1: { 'shareWith/p1': null } });
    expect(sets[4]).toMatchObject({ destroy: ['c1'], onDestroyRemoveEvents: true });
    expect(sets[5]).not.toHaveProperty('onDestroyRemoveEvents');
  });

  it('reports refused calendar changes', async () => {
    const { api } = calendars({
      // A server refuses what the request asked for: one answer per kind of change (a request never both changes and
      // destroys the same calendar).
      'Calendar/set': (args) =>
        args['create']
          ? { notCreated: { calendar: { type: 'invalidProperties' } } }
          : args['update']
            ? { notUpdated: { c1: { type: 'forbidden', description: 'brak praw' } } }
            : { notDestroyed: { c1: { type: 'calendarHasEvent' } } },
    });
    await expect(api.createCalendar({ name: 'x' })).rejects.toThrow('invalidProperties');
    await expect(api.updateCalendar('c1', {})).rejects.toThrow('brak praw');
    await expect(api.removeCalendar('c1')).rejects.toThrow('calendarHasEvent');
  });

  it('reads calendars with their state and changes', async () => {
    const { server, api } = calendars({
      'Calendar/get': () => ({ state: 'k1', list: [{ id: 'c1', name: 'Praca' }] }),
      'Calendar/changes': () => ({ newState: 'k2', created: [], updated: ['c1'], destroyed: [] }),
    });
    expect((await api.calendarList()).state).toBe('k1');
    expect((await api.calendarChanges('k1')).newState).toBe('k2');
    expect(server.calls.at(-1)?.args['sinceState']).toBe('k1');
  });

  it('reads all objects, their changes and single objects by id and by UID', async () => {
    const { server, api } = calendars({
      'CalendarEvent/query': (args) => ({
        ids: (args['filter'] as { uid?: string } | null)?.uid ? ['e1'] : ['e1', 'e2'],
      }),
      'CalendarEvent/get': (args) => ({
        state: 'v1',
        list: ((args['ids'] as string[] | undefined) ?? ['e1', 'e2']).map((id) => ({ id, title: id })),
        notFound: [],
      }),
      'CalendarEvent/changes': () => ({ newState: 'v2', created: ['e3'], updated: [], destroyed: [] }),
    });
    const all = await api.allObjects(10);
    expect(all.list.map((event) => event.id)).toEqual(['e1', 'e2']);
    expect(server.calls[0]?.args['limit']).toBe(10);
    expect((await api.eventChanges('v1')).created).toEqual(['e3']);
    expect((await api.eventsById(['e1'])).list[0]?.id).toBe('e1');
    expect((await api.byUid('uid-1'))?.id).toBe('e1');
  });

  it('answers null when no event has the UID', async () => {
    const { api } = calendars({
      'CalendarEvent/query': () => ({ ids: [] }),
      'CalendarEvent/get': () => ({ list: [], state: 'v', notFound: [] }),
    });
    expect(await api.byUid('x')).toBeNull();
  });

  it('applies several event changes at once and names the refused ones', async () => {
    const { server, api } = calendars({
      'CalendarEvent/set': () => ({
        created: { n1: { id: 'e5' } },
        notUpdated: { e1: { type: 'notFound' } },
      }),
    });
    const outcome = await api.setEvents(
      { create: { n1: { calendarIds: { c1: true }, title: 'x' } }, update: { e1: { title: 'y' } } },
      true,
    );
    expect(outcome).toEqual({ created: { n1: 'e5' }, failures: { e1: { type: 'notFound' } } });
    expect(server.calls[0]?.args['sendSchedulingMessages']).toBe(true);
  });

  it('sends the comment of an answer and notifies on removal when asked to', async () => {
    const { server, api } = calendars({
      'CalendarEvent/set': () => ({ updated: { e1: null }, destroyed: ['e1'] }),
    });
    await api.respond('e1', 'me', 'tentative', 'Dołączę później');
    await api.remove('e1', true);
    await api.update('e1', { title: 'Nowy' }, true);
    expect(server.calls[0]?.args['update']).toEqual({
      e1: {
        'participants/me/participationStatus': 'tentative',
        'participants/me/participationComment': 'Dołączę później',
      },
    });
    expect(server.calls[1]?.args).toMatchObject({ sendSchedulingMessages: true, destroy: ['e1'] });
    expect(server.calls[2]?.args).toMatchObject({ sendSchedulingMessages: true });
  });
});

describe('address book management', () => {
  function contacts(methods: Parameters<typeof scriptedServer>[0]) {
    const server = scriptedServer(methods, { session: calendarSession });
    return { server, api: new ContactsApi(server.client, 'a1') };
  }

  it('creates, renames and removes address books', async () => {
    const { server, api } = contacts({
      'AddressBook/set': (args) =>
        args['create'] ? { created: { book: { id: 'b2' } } } : { updated: { b1: null }, destroyed: ['b1'] },
    });
    expect(await api.createAddressBook('Klienci')).toBe('b2');
    await api.renameAddressBook('b1', 'Firma');
    await api.removeAddressBook('b1');
    expect(server.calls[2]?.args['onDestroyRemoveContents']).toBe(true);
  });

  it('reports refused address book changes', async () => {
    const { api } = contacts({
      'AddressBook/set': () => ({
        notCreated: { book: { type: 'overQuota' } },
        notUpdated: { b1: { type: 'forbidden' } },
        notDestroyed: { b1: { type: 'addressBookHasContents' } },
      }),
    });
    await expect(api.createAddressBook('x')).rejects.toThrow('overQuota');
    await expect(api.renameAddressBook('b1', 'x')).rejects.toThrow('forbidden');
    await expect(api.removeAddressBook('b1')).rejects.toThrow('addressBookHasContents');
  });

  it('reads cards with state, changes and batches of changes', async () => {
    const { server, api } = contacts({
      'AddressBook/get': () => ({ state: 'a1', list: [{ id: 'b1', name: 'Osobiste' }] }),
      'AddressBook/changes': () => ({ newState: 'a2', created: [], updated: [], destroyed: [] }),
      'ContactCard/query': () => ({ ids: ['k1'] }),
      'ContactCard/get': () => ({ state: 'k1', list: [{ id: 'k1' }], notFound: [] }),
      'ContactCard/changes': () => ({ newState: 'k2', created: [], updated: ['k1'], destroyed: [] }),
      'ContactCard/set': () => ({ created: { n: { id: 'k5' } }, notUpdated: { k1: { type: 'forbidden' } } }),
    });
    expect((await api.addressBookList()).state).toBe('a1');
    expect((await api.addressBookChanges('a1')).newState).toBe('a2');
    expect((await api.allCards()).state).toBe('k1');
    expect((await api.cardChanges('k1')).updated).toEqual(['k1']);
    expect((await api.cardsById(['k1'])).list).toHaveLength(1);
    const outcome = await api.setCards({
      create: { n: { addressBookIds: { b1: true } } },
      update: { k1: {} },
    });
    expect(outcome).toEqual({ created: { n: 'k5' }, failures: { k1: { type: 'forbidden' } } });
    expect(server.calls.length).toBeGreaterThan(5);
  });
});

describe('calendar part of a draft', () => {
  it('adds the iCalendar text next to the message text', () => {
    const draft = buildDraftObject({ calendar: 'BEGIN:VCALENDAR\r\nEND:VCALENDAR\r\n' });
    expect(draft['bodyStructure']).toEqual({
      type: 'multipart/alternative',
      subParts: [
        { partId: 'text', type: 'text/plain' },
        { partId: 'calendar', type: 'text/calendar' },
      ],
    });
    expect((draft['bodyValues'] as Record<string, { value: string }>)['calendar']?.value).toContain(
      'VCALENDAR',
    );
  });

  it('nests the calendar and the attachments of a message with markup', () => {
    const draft = buildDraftObject({
      calendar: 'x',
      htmlBody: '<p>x</p>',
      attachments: [{ blobId: 'b', type: 'text/plain', name: 'a.txt', size: 1 }],
    });
    const structure = draft['bodyStructure'] as {
      type: string;
      subParts: { type: string; subParts?: unknown[] }[];
    };
    expect(structure.type).toBe('multipart/mixed');
    expect(structure.subParts[0]?.subParts).toHaveLength(3);
  });
});

describe('sharing levels', () => {
  it('maps levels to rights and rights back to levels', async () => {
    const { CALENDAR_ACCESS, accessOf, canWrite } = await import('../src/calendars.ts');
    expect(accessOf(CALENDAR_ACCESS['free-busy'])).toBe('free-busy');
    expect(accessOf(CALENDAR_ACCESS.read)).toBe('read');
    expect(accessOf(CALENDAR_ACCESS.write)).toBe('write');
    expect(accessOf({ mayWriteOwn: true })).toBe('write');
    expect(accessOf(null)).toBe('free-busy');
    expect(canWrite({ myRights: null })).toBe(true);
    expect(canWrite({})).toBe(true);
    expect(canWrite({ myRights: CALENDAR_ACCESS.read })).toBe(false);
    expect(canWrite({ myRights: CALENDAR_ACCESS.write })).toBe(true);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
