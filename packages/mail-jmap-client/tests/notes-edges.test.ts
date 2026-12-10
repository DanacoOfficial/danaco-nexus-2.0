// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/notes-edges.test.ts
// Responsibility:   Implements notes-edges.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { NotesApi, type NoteDraft } from '../src/notes.ts';
import { type Methods, scriptedServer } from './test-support/server.ts';

const draft: NoteDraft = {
  id: 'note-1',
  title: 'Zakupy',
  html: '<p>mleko</p>',
  text: 'mleko',
  tags: [],
  pinned: false,
  links: [],
  folderId: 'notes',
};

const rootOnly = { list: [{ id: 'notes', name: 'Notes', parentId: null }] };

function notesApi(methods: Methods) {
  const server = scriptedServer({ 'Mailbox/get': () => rootOnly, ...methods });
  return { server, api: new NotesApi(server.client, 'a1') };
}

describe('NotesApi when the server answers little', () => {
  it('opens on the mail account of the session', async () => {
    const server = scriptedServer({});
    const api = await NotesApi.open(server.client);
    expect(api.accountId).toBe('a1');
  });

  it('names the reason when the Notes folder cannot be created, and says so when no reason is given', async () => {
    const empty = scriptedServer({
      'Mailbox/get': () => ({ list: [] }),
      'Mailbox/set': () => ({ notCreated: { notes: { type: 'forbidden' } } }),
    });
    await expect(new NotesApi(empty.client, 'a1').folders()).rejects.toThrow('forbidden');
    const silent = scriptedServer({ 'Mailbox/get': () => ({ list: [] }), 'Mailbox/set': () => ({}) });
    await expect(new NotesApi(silent.client, 'a1').folders()).rejects.toThrow('notes folder not created');
  });

  it('says so when a folder cannot be created and no reason is given', async () => {
    const { api } = notesApi({ 'Mailbox/set': () => ({}) });
    await expect(api.createFolder('Dom')).rejects.toThrow('folder not created');
  });

  it('says so when a note cannot be stored and no reason is given', async () => {
    const { api } = notesApi({ 'Email/set': () => ({}) });
    await expect(api.save(draft)).rejects.toThrow('note not saved');
  });

  it('saves a note that replaces nothing and reports a refusal to remove the old one by its type alone', async () => {
    const created = { created: { note: { id: 'e9' } } };
    const { api } = notesApi({ 'Email/set': () => created });
    await expect(api.save(draft)).resolves.toMatchObject({ emailId: 'e9' });
    const refusing = notesApi({
      'Email/set': (args) => (args['create'] ? created : { notDestroyed: { e1: { type: 'forbidden' } } }),
    });
    await expect(refusing.api.save(draft, 'e1')).rejects.toThrow('forbidden');
  });

  it('reads a message that has no subject and no HTML as a note with the text it has', async () => {
    const { api } = notesApi({
      'Email/query': () => ({ ids: ['e1'] }),
      'Email/get': () => ({
        state: 'm1',
        list: [
          {
            id: 'e1',
            mailboxIds: { notes: true },
            keywords: {},
            subject: null,
            receivedAt: '2026-10-01T10:00:00Z',
            preview: 'Podgląd',
            textBody: [{}],
            htmlBody: [],
            bodyValues: {},
          },
        ],
      }),
    });
    const snapshot = await api.snapshot();
    expect(snapshot.notes).toHaveLength(1);
    expect(snapshot.notes[0]).toMatchObject({ emailId: 'e1', text: 'Podgląd', folderId: 'notes' });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
