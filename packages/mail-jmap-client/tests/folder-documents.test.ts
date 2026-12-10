// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/folder-documents.test.ts
// Responsibility:   Implements folder-documents.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { FolderDocuments } from '../src/folder-documents.ts';
import { type Methods, scriptedServer } from './test-support/server.ts';

const FOLDER = 'Dokumenty';

function documents(methods: Methods = {}) {
  const server = scriptedServer({
    'Mailbox/get': () => ({ list: [{ id: 'docs', name: FOLDER, parentId: null }] }),
    ...methods,
  });
  return { server, store: new FolderDocuments(server.client, 'a1', FOLDER) };
}

const callsOf = (server: ReturnType<typeof documents>['server'], name: string) =>
  server.calls.filter((call) => call.name === name);

describe('the folder of the documents', () => {
  it('finds the folder at the top level and asks for it only once', async () => {
    const { server, store } = documents();
    expect(await store.mailbox()).toBe('docs');
    expect(await store.mailbox()).toBe('docs');
    expect(callsOf(server, 'Mailbox/get')).toHaveLength(1);
    expect(callsOf(server, 'Mailbox/set')).toHaveLength(0);
  });

  it('creates the folder when only a nested folder has the name', async () => {
    const { server, store } = documents({
      'Mailbox/get': () => ({ list: [{ id: 'nested', name: FOLDER, parentId: 'root' }] }),
      'Mailbox/set': () => ({ created: { folder: { id: 'new' } } }),
    });
    expect(await store.mailbox()).toBe('new');
    expect(callsOf(server, 'Mailbox/set')[0]?.args['create']).toEqual({
      folder: { name: FOLDER, parentId: null },
    });
  });

  it('names the reason when the folder cannot be created', async () => {
    const refused = documents({
      'Mailbox/get': () => ({ list: [] }),
      'Mailbox/set': () => ({ notCreated: { folder: { type: 'forbidden' } } }),
    });
    await expect(refused.store.mailbox()).rejects.toThrow('forbidden');
    const silent = documents({ 'Mailbox/get': () => ({ list: [] }), 'Mailbox/set': () => ({}) });
    await expect(silent.store.mailbox()).rejects.toThrow('folder not created');
  });
});

describe('listing documents', () => {
  const emails = [
    {
      id: 'd1',
      subject: 'Plan',
      receivedAt: '2026-10-01T10:00:00Z',
      preview: 'podgląd',
      textBody: [{ partId: 't' }],
      htmlBody: [{ partId: 'h' }],
      bodyValues: { t: { value: 'tekst' }, h: { value: '<p>tekst</p>' } },
    },
    {
      id: 'd2',
      receivedAt: '2026-10-02T10:00:00Z',
      preview: 'tylko podgląd',
      textBody: [{}],
      htmlBody: [],
      bodyValues: {},
    },
  ];

  it('reads the name, the bodies and the time, and falls back to the preview', async () => {
    const { server, store } = documents({
      'Email/query': () => ({ ids: ['d1', 'd2'] }),
      'Email/get': () => ({ list: emails }),
    });
    expect(await store.list()).toEqual([
      { id: 'd1', name: 'Plan', text: 'tekst', html: '<p>tekst</p>', updatedAt: '2026-10-01T10:00:00Z' },
      { id: 'd2', name: '', text: 'tylko podgląd', html: null, updatedAt: '2026-10-02T10:00:00Z' },
    ]);
    expect(callsOf(server, 'Email/query')[0]?.args).toMatchObject({
      filter: { inMailbox: 'docs' },
      sort: [{ property: 'receivedAt', isAscending: false }],
      limit: 200,
    });
  });

  it('passes on the limit it was given', async () => {
    const { server, store } = documents({
      'Email/query': () => ({ ids: [] }),
      'Email/get': () => ({ list: [] }),
    });
    expect(await store.list(5)).toEqual([]);
    expect(callsOf(server, 'Email/query')[0]?.args['limit']).toBe(5);
  });
});

describe('saving and removing documents', () => {
  const created = { created: { document: { id: 'saved' } } };

  it('stores the text, and the HTML only when there is some', async () => {
    const { server, store } = documents({ 'Email/set': () => created });
    expect(await store.save({ name: 'Plan', text: 'tekst' })).toBe('saved');
    expect(await store.save({ name: 'Plan', text: 'tekst', html: '<p>tekst</p>' })).toBe('saved');
    const [plain, rich] = callsOf(server, 'Email/set').map(
      (call) => (call.args['create'] as Record<string, Record<string, unknown>>)['document'] ?? {},
    );
    expect(plain).toMatchObject({
      subject: 'Plan',
      mailboxIds: { docs: true },
      bodyValues: { text: { value: 'tekst' } },
    });
    expect(plain).not.toHaveProperty('htmlBody');
    expect(rich).toMatchObject({
      htmlBody: [{ partId: 'html', type: 'text/html' }],
      bodyValues: { html: { value: '<p>tekst</p>' } },
    });
  });

  it('names the reason when the document is not saved', async () => {
    const refused = documents({ 'Email/set': () => ({ notCreated: { document: { type: 'overQuota' } } }) });
    await expect(refused.store.save({ name: 'A', text: 'b' })).rejects.toThrow('overQuota');
    const silent = documents({ 'Email/set': () => ({}) });
    await expect(silent.store.save({ name: 'A', text: 'b' })).rejects.toThrow('document not saved');
  });

  it('removes the previous version after the new one is stored and ignores one that is already gone', async () => {
    const { server, store } = documents({
      'Email/set': (args) => ('destroy' in args ? { notDestroyed: { old: { type: 'notFound' } } } : created),
    });
    expect(await store.save({ name: 'A', text: 'b' }, 'old')).toBe('saved');
    expect(callsOf(server, 'Email/set').map((call) => Object.keys(call.args).includes('destroy'))).toEqual([
      false,
      true,
    ]);
  });

  it('reports a previous version that cannot be removed, by its description or by its type', async () => {
    const described = documents({
      'Email/set': (args) =>
        'destroy' in args
          ? { notDestroyed: { old: { type: 'forbidden', description: 'Nie wolno' } } }
          : created,
    });
    await expect(described.store.save({ name: 'A', text: 'b' }, 'old')).rejects.toThrow('Nie wolno');
    const bare = documents({
      'Email/set': (args) => ('destroy' in args ? { notDestroyed: { old: { type: 'forbidden' } } } : created),
    });
    await expect(bare.store.save({ name: 'A', text: 'b' }, 'old')).rejects.toThrow('forbidden');
  });

  it('removes a document and reports why it could not', async () => {
    const ok = documents({ 'Email/set': () => ({}) });
    await expect(ok.store.remove('d1')).resolves.toBeUndefined();
    const refused = documents({
      'Email/set': () => ({ notDestroyed: { d1: { type: 'forbidden', description: 'Nie wolno' } } }),
    });
    await expect(refused.store.remove('d1')).rejects.toThrow('Nie wolno');
    const bare = documents({ 'Email/set': () => ({ notDestroyed: { d1: { type: 'forbidden' } } }) });
    await expect(bare.store.remove('d1')).rejects.toThrow('forbidden');
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
