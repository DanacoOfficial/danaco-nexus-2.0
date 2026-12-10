// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/settings.test.ts
// Responsibility:   Implements settings.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { DEFAULT_SETTINGS, parseSettings, SettingsApi, SETTINGS_MAILBOX, TemplatesApi } from '../src/settings.ts';
import { scriptedServer } from './test-support/server.ts';

describe('stored settings', () => {
  it('falls back to defaults for anything missing or malformed', () => {
    expect(parseSettings(null)).toEqual(DEFAULT_SETTINGS);
    expect(parseSettings([])).toEqual(DEFAULT_SETTINGS);
    expect(parseSettings({ undoSeconds: 'x', density: 'huge', readingPane: 1, categories: 'no' })).toEqual(
      DEFAULT_SETTINGS,
    );
  });

  it('keeps valid values and clamps the undo window', () => {
    expect(parseSettings({ undoSeconds: 500 }).undoSeconds).toBe(60);
    expect(parseSettings({ undoSeconds: -4 }).undoSeconds).toBe(0);
    expect(parseSettings({ undoSeconds: 7.6 }).undoSeconds).toBe(8);
    const settings = parseSettings({
      density: 'compact',
      readingPane: 'bottom',
      language: 'en',
      conversations: false,
      receiptPolicy: 'never',
      phishingReportAddress: 'abuse@example.com',
      defaultIdentityId: 'i2',
      shortcuts: { compose: 'n', bad: 3 },
      categories: [
        { id: 'pilne', name: 'Pilne', color: 'red' },
        { id: 'Bad Id', name: 'x', color: 'red' },
        { id: 'bezkoloru', name: 'Bez koloru' },
        { id: 'pusta', name: '' },
      ],
    });
    expect(settings).toMatchObject({
      density: 'compact',
      readingPane: 'bottom',
      language: 'en',
      conversations: false,
      receiptPolicy: 'never',
      phishingReportAddress: 'abuse@example.com',
      defaultIdentityId: 'i2',
      shortcuts: { compose: 'n' },
    });
    expect(settings.categories).toEqual([
      { id: 'pilne', name: 'Pilne', color: 'red' },
      { id: 'bezkoloru', name: 'Bez koloru', color: 'gray' },
    ]);
  });
});

/** Mailbox and message store of the fake server, enough for documents kept as messages. */
function accountServer(initial: Record<string, { subject: string; text: string }> = {}) {
  const messages = new Map(Object.entries(initial));
  const folders = [{ id: 'f1', name: SETTINGS_MAILBOX, parentId: null }];
  let created = 0;
  return scriptedServer({
    'Mailbox/get': () => ({ list: folders }),
    'Mailbox/set': (args) => {
      const folder = (args['create'] as Record<string, { name: string }>)['folder'];
      folders.push({ id: `f${String(folders.length + 1)}`, name: folder?.name ?? '', parentId: null });
      return { created: { folder: { id: `f${String(folders.length)}` } } };
    },
    'Email/query': () => ({ ids: [...messages.keys()] }),
    'Email/get': (args) => ({
      list: (args['#ids'] === undefined ? [] : [...messages.entries()]).map(([id, message]) => ({
        id,
        subject: message.subject,
        receivedAt: '2026-10-11T08:00:00Z',
        preview: message.text,
        textBody: [{ partId: 'text', type: 'text/plain' }],
        htmlBody: [],
        bodyValues: { text: { value: message.text } },
      })),
    }),
    'Email/set': (args) => {
      const create = args['create'] as
        Record<string, { subject: string; bodyValues: { text: { value: string } } }> | undefined;
      if (create?.['document']) {
        created += 1;
        const id = `m${String(created)}`;
        messages.set(id, {
          subject: create['document'].subject,
          text: create['document'].bodyValues.text.value,
        });
        return { created: { document: { id } } };
      }
      const destroy = args['destroy'] as string[];
      for (const id of destroy) messages.delete(id);
      return { destroyed: destroy };
    },
  });
}

describe('settings stored in the account', () => {
  it('loads defaults when nothing is stored yet', async () => {
    const api = new SettingsApi(accountServer().client, 'a1');
    expect(await api.load()).toEqual(DEFAULT_SETTINGS);
  });

  it('saves a change on top of what is stored and replaces the old document', async () => {
    const server = accountServer({
      old: { subject: 'settings', text: JSON.stringify({ density: 'compact' }) },
    });
    const api = new SettingsApi(server.client, 'a1');
    const saved = await api.update({ undoSeconds: 20 });
    expect(saved).toMatchObject({ density: 'compact', undoSeconds: 20 });
    const again = await api.update({ language: 'en' });
    expect(again).toMatchObject({ density: 'compact', undoSeconds: 20, language: 'en' });
    expect(server.calls.filter((call) => call.args['destroy']).map((call) => call.args['destroy'])).toEqual([
      ['old'],
      ['m1'],
    ]);
  });

  it('treats a damaged document as defaults', async () => {
    const api = new SettingsApi(
      accountServer({ x: { subject: 'settings', text: '{not json' } }).client,
      'a1',
    );
    expect(await api.load()).toEqual(DEFAULT_SETTINGS);
  });

  it('opens on the primary mail account', async () => {
    const api = await SettingsApi.open(accountServer().client);
    expect(api).toBeInstanceOf(SettingsApi);
  });
});

describe('templates', () => {
  it('stores, lists by name and removes templates', async () => {
    const server = accountServer();
    const templates = new TemplatesApi(server.client, 'a1');
    await templates.save({ name: 'Zażalenie', text: 'a', html: null });
    await templates.save({ name: 'Ankieta', text: 'b', html: null });
    expect((await templates.list()).map((template) => template.name)).toEqual(['Ankieta', 'Zażalenie']);
    await templates.remove('m1');
    expect((await templates.list()).map((template) => template.name)).toEqual(['Ankieta']);
    expect(await TemplatesApi.open(server.client)).toBeInstanceOf(TemplatesApi);
  });
});

describe('calendar settings', () => {
  it('reads feeds, task lists, week start, zone and default reminder', () => {
    const settings = parseSettings({
      calendarFeeds: [
        { id: 'f1', name: 'Święta', url: 'https://example.com/pl.ics', color: 'red' },
        { id: 'f2', url: 'webcal://nie' },
        { id: 'f3', url: 'http://example.com/a.ics' },
        'x',
      ],
      taskLists: ['c1', 4],
      weekStartsOn: 0,
      timeZone: 'Europe/Warsaw',
      defaultReminderMinutes: 30.4,
    });
    expect(settings.calendarFeeds).toEqual([
      { id: 'f1', name: 'Święta', url: 'https://example.com/pl.ics', color: 'red' },
      { id: 'f3', name: 'http://example.com/a.ics', url: 'http://example.com/a.ics', color: 'gray' },
    ]);
    expect(settings).toMatchObject({
      taskLists: ['c1'],
      weekStartsOn: 0,
      timeZone: 'Europe/Warsaw',
      defaultReminderMinutes: 30,
    });
  });

  it('allows no default reminder and falls back for bad values', () => {
    expect(parseSettings({ defaultReminderMinutes: null }).defaultReminderMinutes).toBeNull();
    expect(parseSettings({ defaultReminderMinutes: -5 }).defaultReminderMinutes).toBe(15);
    expect(parseSettings({ weekStartsOn: 5, timeZone: 3 })).toMatchObject({ weekStartsOn: 1, timeZone: '' });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
