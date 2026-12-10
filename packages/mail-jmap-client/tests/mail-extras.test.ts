// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/mail-extras.test.ts
// Responsibility:   Implements mail-extras.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { MailApi, MailboxError } from '../src/mail.ts';
import { CAPABILITIES } from '../src/types.ts';
import { scriptedServer } from './test-support/server.ts';

describe('folders', () => {
  it('creates, renames, moves, subscribes and deletes through Mailbox/set', async () => {
    const server = scriptedServer({
      'Mailbox/set': (args) => ({ created: args['create'] ? { folder: { id: 'new' } } : null }),
    });
    const api = new MailApi(server.client, 'a1');
    expect(await api.createMailbox('Projekty', 'parent')).toBe('new');
    await api.renameMailbox('m1', 'Dom');
    await api.moveMailbox('m1', null);
    await api.setSubscribed('m1', false);
    await api.destroyMailbox('m1', true);
    expect(server.calls.map((call) => call.args)).toEqual([
      { accountId: 'a1', create: { folder: { name: 'Projekty', parentId: 'parent' } } },
      { accountId: 'a1', update: { m1: { name: 'Dom' } } },
      { accountId: 'a1', update: { m1: { parentId: null } } },
      { accountId: 'a1', update: { m1: { isSubscribed: false } } },
      { accountId: 'a1', destroy: ['m1'], onDestroyRemoveEmails: true },
    ]);
  });

  it('names the reason when the server refuses a folder change', async () => {
    const server = scriptedServer({
      'Mailbox/set': () => ({ notDestroyed: { m1: { type: 'mailboxHasEmail', description: 'not empty' } } }),
    });
    const error = await new MailApi(server.client, 'a1')
      .destroyMailbox('m1', false)
      .catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(MailboxError);
    expect(error).toMatchObject({ type: 'mailboxHasEmail', description: 'not empty' });
  });
});

describe('identities', () => {
  it('creates and updates an identity with its signatures, and deletes one', async () => {
    const server = scriptedServer({
      'Identity/set': (args) => ({ created: args['create'] ? { identity: { id: 'i9' } } : null }),
    });
    const api = new MailApi(server.client, 'a1');
    const fields = {
      name: 'Jan',
      replyTo: null,
      bcc: null,
      textSignature: 'Jan',
      htmlSignature: '<p>Jan</p>',
    };
    expect(await api.saveIdentity({ ...fields, email: 'jan@example.com' })).toBe('i9');
    expect(await api.saveIdentity({ ...fields, id: 'i1' })).toBe('i1');
    await api.deleteIdentity('i1');
    expect(server.calls[0]?.args['create']).toEqual({ identity: { ...fields, email: 'jan@example.com' } });
    expect(server.calls[1]?.args['update']).toEqual({ i1: fields });
    expect(server.calls[2]?.args['destroy']).toEqual(['i1']);
    expect(server.calls[0]?.using).toContain(CAPABILITIES.submission);
  });

  it('reports what the server refused', async () => {
    const server = scriptedServer({
      'Identity/set': () => ({
        notCreated: { identity: { type: 'forbiddenFrom', description: 'not yours' } },
        notUpdated: { i1: { type: 'invalidProperties' } },
        notDestroyed: { i1: { type: 'notFound' } },
      }),
    });
    const api = new MailApi(server.client, 'a1');
    const fields = { name: 'Jan', replyTo: null, bcc: null, textSignature: '', htmlSignature: '' };
    await expect(api.saveIdentity({ ...fields, email: 'x@example.com' })).rejects.toThrow(
      'forbiddenFrom (not yours)',
    );
    await expect(api.saveIdentity({ ...fields, id: 'i1' })).rejects.toThrow('invalidProperties');
    await expect(api.deleteIdentity('i1')).rejects.toThrow('notFound');
  });

  it('answers an empty id when the server does not return the created identity', async () => {
    const server = scriptedServer({ 'Identity/set': () => ({}) });
    const id = await new MailApi(server.client, 'a1').saveIdentity({
      name: 'Jan',
      email: 'jan@example.com',
      replyTo: null,
      bcc: null,
      textSignature: '',
      htmlSignature: '',
    });
    expect(id).toBe('');
  });
});

describe('messages as received', () => {
  it('queries ids for a whole folder', async () => {
    const server = scriptedServer({ 'Email/query': () => ({ ids: ['e1', 'e2'] }) });
    const api = new MailApi(server.client, 'a1');
    expect(await api.queryIds({ inMailbox: 'inbox' }, 500)).toEqual(['e1', 'e2']);
    await api.queryIds(undefined, 10);
    expect(server.calls[0]?.args).toMatchObject({ filter: { inMailbox: 'inbox' }, limit: 500 });
    expect(server.calls[1]?.args).toMatchObject({ filter: null, limit: 10 });
  });

  it('builds the download address of the source', async () => {
    const api = new MailApi(scriptedServer({}).client, 'a1');
    expect(await api.rawMessageUrl('b1', 'wiadomosc.eml')).toBe(
      'https://mail.example.com/jmap/download/a1/b1/wiadomosc.eml?accept=message%2Frfc822',
    );
  });

  it('sends a read receipt, and reports a refusal', async () => {
    const accepted = scriptedServer({ 'MDN/send': () => ({}) });
    await new MailApi(accepted.client, 'a1').sendReadReceipt('e1', 'i1', 'Potwierdzenie', 'Przeczytano');
    expect(accepted.calls[0]).toMatchObject({
      name: 'MDN/send',
      args: { identityId: 'i1', send: { receipt: { forEmailId: 'e1', subject: 'Potwierdzenie' } } },
    });
    expect(accepted.calls[0]?.using).toContain(CAPABILITIES.mdn);
    const refused = scriptedServer({
      'MDN/send': () => ({ notSent: { receipt: { type: 'mdnAlreadySent' } } }),
    });
    await expect(new MailApi(refused.client, 'a1').sendReadReceipt('e1', 'i1', 's', 't')).rejects.toThrow(
      'mdnAlreadySent',
    );
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
