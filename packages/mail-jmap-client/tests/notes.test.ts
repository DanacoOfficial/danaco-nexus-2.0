// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/notes.test.ts
// Responsibility:   Implements notes.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { NotesApi, type NoteDraft } from '../src/notes.ts';
import { serializeNote } from '../src/note-format.ts';
import { scriptedServer } from './test-support/server.ts';

const document = serializeNote({
  uid: 'note-1',
  title: 'Zakupy',
  html: '<p>mleko, chleb</p>',
  tags: ['dom', 'Łódź'],
  links: [{ type: 'message', ref: '<a@b>', title: 'Lista' }],
});

const stored = {
  id: 'e1',
  mailboxIds: { notes: true },
  keywords: { $seen: true, $pinned: true, '$tag-dom': true, '$tag-lodz': true },
  subject: 'Zakupy',
  receivedAt: '2026-09-30T10:00:00Z',
  preview: 'mleko',
  textBody: [{ partId: 't' }],
  htmlBody: [{ partId: 'h' }],
  bodyValues: { t: { value: 'mleko, chleb' }, h: { value: document } },
};

const draft: NoteDraft = {
  id: 'note-1',
  title: 'Zakupy',
  html: '<p>mleko</p>',
  text: 'mleko',
  tags: ['dom'],
  pinned: true,
  links: [],
  folderId: 'notes',
};

function notesServer(
  overrides: Record<string, (args: Record<string, unknown>) => Record<string, unknown>> = {},
) {
  return scriptedServer({
    'Mailbox/get': () => ({
      list: [
        { id: 'notes', name: 'Notes', parentId: null },
        { id: 'work', name: 'Praca', parentId: 'notes' },
        { id: 'deep', name: 'Projekty', parentId: 'work' },
        { id: 'inbox', name: 'Inbox', parentId: null },
      ],
    }),
    'Email/query': () => ({ ids: ['e1'] }),
    'Email/get': () => ({ state: 'm1', list: [stored] }),
    ...overrides,
  });
}

describe('NotesApi', () => {
  it('lists the notes tree with every subfolder and nothing else', async () => {
    const api = new NotesApi(notesServer().client, 'a1');
    expect((await api.folders()).map((folder) => folder.id)).toEqual(['notes', 'work', 'deep']);
  });

  it('creates the root folder when the account has none', async () => {
    const server = scriptedServer({
      'Mailbox/get': () => ({ list: [{ id: 'inbox', name: 'Inbox', parentId: null }] }),
      'Mailbox/set': () => ({ created: { notes: { id: 'n9' } } }),
    });
    const api = new NotesApi(server.client, 'a1');
    expect((await api.folders()).map((folder) => folder.id)).toContain('n9');
  });

  it('refuses to continue when the root folder cannot be created', async () => {
    const server = scriptedServer({
      'Mailbox/get': () => ({ list: [] }),
      'Mailbox/set': () => ({ notCreated: { notes: { type: 'overQuota' } } }),
    });
    await expect(new NotesApi(server.client, 'a1').folders()).rejects.toThrow('overQuota');
  });

  it('reads a snapshot: metadata from the document, tags and pin from the message', async () => {
    const server = notesServer();
    const api = new NotesApi(server.client, 'a1');
    const snapshot = await api.snapshot();
    expect(snapshot.state).toBe('m1');
    expect(snapshot.notes).toEqual([
      {
        id: 'note-1',
        emailId: 'e1',
        folderId: 'notes',
        title: 'Zakupy',
        html: '<p>mleko, chleb</p>',
        text: 'mleko, chleb',
        tags: ['dom', 'Łódź'],
        pinned: true,
        links: [{ type: 'message', ref: '<a@b>', title: 'Lista' }],
        updatedAt: '2026-09-30T10:00:00Z',
      },
    ]);
    const query = server.calls.find((call) => call.name === 'Email/query');
    expect(query?.args['filter']).toEqual({
      operator: 'OR',
      conditions: [{ inMailbox: 'notes' }, { inMailbox: 'work' }, { inMailbox: 'deep' }],
    });
  });

  it('adds tags that only the keywords know about and treats foreign notes as plain content', async () => {
    const foreign = {
      ...stored,
      id: 'e2',
      keywords: { '$tag-poczta': true },
      htmlBody: [{ partId: 'h' }],
      bodyValues: { h: { value: '<p>z telefonu</p>' }, t: { value: 'z telefonu' } },
    };
    const api = new NotesApi(
      notesServer({ 'Email/get': () => ({ state: 'm2', list: [foreign] }) }).client,
      'a1',
    );
    const [note] = (await api.snapshot()).notes;
    expect(note).toMatchObject({ id: 'e2', tags: ['poczta'], pinned: false, html: '<p>z telefonu</p>' });
  });

  it('skips messages that sit outside the notes tree and reports them as others', async () => {
    const elsewhere = { ...stored, id: 'e3', mailboxIds: { inbox: true } };
    const api = new NotesApi(
      notesServer({ 'Email/get': () => ({ state: 'm3', list: [stored, elsewhere] }) }).client,
      'a1',
    );
    const result = await api.notesAmong(['e1', 'e3', 'e4']);
    expect(result.notes.map((note) => note.emailId)).toEqual(['e1']);
    expect(result.others).toEqual(['e3', 'e4']);
    expect(await api.notesAmong([])).toEqual({ notes: [], others: [], state: '' });
    const onlyMail = new NotesApi(
      notesServer({ 'Email/get': () => ({ state: 'm4', list: [elsewhere] }) }).client,
      'a1',
    );
    expect(await onlyMail.notesAmong(['e3'])).toEqual({ notes: [], others: ['e3'], state: 'm4' });
  });

  it('saves a new message first and removes the old version afterwards', async () => {
    const server = notesServer({
      'Email/set': (args) => (args['create'] ? { created: { note: { id: 'e9' } } } : { destroyed: ['e1'] }),
    });
    const api = new NotesApi(server.client, 'a1');
    const saved = await api.save(draft, 'e1');
    expect(saved).toMatchObject({ id: 'note-1', emailId: 'e9', pinned: true });
    const sets = server.calls.filter((call) => call.name === 'Email/set');
    expect(sets.map((call) => Object.keys(call.args).filter((key) => key !== 'accountId'))).toEqual([
      ['create'],
      ['destroy'],
    ]);
    const created = (sets[0]?.args['create'] as Record<string, Record<string, unknown>>)['note'];
    expect(created?.['keywords']).toEqual({ $seen: true, $pinned: true, '$tag-dom': true });
    expect(created?.['mailboxIds']).toEqual({ notes: true });
  });

  it('keeps a saved note when its previous version is already gone, but not on other refusals', async () => {
    let refusal = 'notFound';
    const server = notesServer({
      'Email/set': (args) =>
        args['create']
          ? { created: { note: { id: 'e9' } } }
          : { notDestroyed: { e1: { type: refusal, description: 'x' } } },
    });
    const api = new NotesApi(server.client, 'a1');
    await expect(api.save(draft, 'e1')).resolves.toMatchObject({ emailId: 'e9' });
    refusal = 'forbidden';
    await expect(api.save(draft, 'e1')).rejects.toThrow('x');
  });

  it('reports a note that could not be stored', async () => {
    const server = notesServer({ 'Email/set': () => ({ notCreated: { note: { type: 'overQuota' } } }) });
    await expect(new NotesApi(server.client, 'a1').save(draft)).rejects.toThrow('overQuota');
  });

  it('pins, moves and removes with patches and reports refusals', async () => {
    let refuse = false;
    const server = notesServer({
      'Email/set': (args) =>
        refuse
          ? { notUpdated: { e1: { type: 'forbidden' } }, notDestroyed: { e1: { type: 'forbidden' } } }
          : { updated: { e1: null }, destroyed: args['destroy'] ?? null },
    });
    const api = new NotesApi(server.client, 'a1');
    await api.setPinned('e1', true);
    await api.setPinned('e1', false);
    await api.move('e1', 'work');
    await api.remove('e1');
    const updates = server.calls
      .filter((call) => call.name === 'Email/set')
      .map((call) => call.args['update']);
    expect(updates[0]).toEqual({ e1: { 'keywords/$pinned': true } });
    expect(updates[1]).toEqual({ e1: { 'keywords/$pinned': null } });
    expect(updates[2]).toEqual({ e1: { mailboxIds: { work: true } } });
    refuse = true;
    await expect(api.setPinned('e1', true)).rejects.toThrow('forbidden');
    await expect(api.remove('e1')).rejects.toThrow('forbidden');
  });

  it('manages subfolders', async () => {
    let refuse = false;
    const server = notesServer({
      'Mailbox/set': () =>
        refuse
          ? {
              notCreated: { folder: { type: 'invalidProperties' } },
              notUpdated: { work: { type: 'forbidden' } },
              notDestroyed: { work: { type: 'forbidden' } },
            }
          : { created: { folder: { id: 'f7' } }, updated: { work: null }, destroyed: ['work'] },
    });
    const api = new NotesApi(server.client, 'a1');
    expect(await api.createFolder('Dom')).toBe('f7');
    expect(await api.createFolder('Remonty', 'work')).toBe('f7');
    await api.renameFolder('work', 'Firma');
    await api.removeFolder('work');
    const sets = server.calls.filter((call) => call.name === 'Mailbox/set');
    expect(sets[0]?.args['create']).toEqual({ folder: { name: 'Dom', parentId: 'notes' } });
    expect(sets[3]?.args['onDestroyRemoveEmails']).toBe(true);
    refuse = true;
    await expect(api.createFolder('X')).rejects.toThrow('invalidProperties');
    await expect(api.renameFolder('work', 'X')).rejects.toThrow('forbidden');
    await expect(api.removeFolder('work')).rejects.toThrow('forbidden');
  });

  it('finds the message a note links to by its Message-ID', async () => {
    const server = notesServer({ 'Email/query': () => ({ ids: ['e5'] }) });
    const api = new NotesApi(server.client, 'a1');
    expect(await api.findMessage('<a@b>')).toBe('e5');
    expect(server.calls.at(-1)?.args['filter']).toEqual({ header: ['Message-ID', '<a@b>'] });
    const none = new NotesApi(notesServer({ 'Email/query': () => ({ ids: [] }) }).client, 'a1');
    expect(await none.findMessage('<x@y>')).toBeNull();
  });

  it('lists changed messages since a state', async () => {
    const server = notesServer({ 'Email/changes': () => ({ created: ['e1'], updated: [], destroyed: [] }) });
    const api = new NotesApi(server.client, 'a1');
    expect(await api.changes('m0')).toMatchObject({ created: ['e1'] });
    expect(server.calls.at(-1)?.args['sinceState']).toBe('m0');
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
