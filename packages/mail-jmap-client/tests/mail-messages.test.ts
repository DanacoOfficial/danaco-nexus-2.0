// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/mail-messages.test.ts
// Responsibility:   Implements mail-messages.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { JmapClient, expandTemplate } from '../src/client.ts';
import { JmapMethodError, JmapRequestError } from '../src/errors.ts';
import { MailApi, MailboxError } from '../src/mail.ts';
import { scriptedServer, session } from './test-support/server.ts';

const RAW = new TextEncoder().encode('Subject: Tajne\r\n\r\ntreść');
const DRAFT = {
  identity: { name: 'Jan', email: 'jan@example.com' },
  to: [{ email: 'anna@example.com' }],
  subject: 'Temat',
  textBody: 'Treść',
};

describe('drafts', () => {
  it('saves a draft without a previous version to remove', async () => {
    const server = scriptedServer({ 'Email/set': () => ({ created: { draft: { id: 'd1' } } }) });
    expect(await new MailApi(server.client, 'a1').saveDraft(DRAFT, 'drafts')).toBe('d1');
    expect(server.calls).toHaveLength(1);
  });

  it('puts the Autocrypt header into the draft when there is one', () => {
    const object = MailApi.draftObject(
      { ...DRAFT, autocrypt: 'addr=jan@example.com; keydata=AAAA' },
      'drafts',
    );
    expect(object['header:Autocrypt:asText']).toBe('addr=jan@example.com; keydata=AAAA');
    expect(MailApi.draftObject(DRAFT, 'drafts')).not.toHaveProperty(['header:Autocrypt:asText']);
  });

  it('uploads bytes, imports them as a draft and removes the previous version afterwards', async () => {
    const server = scriptedServer({
      'Email/import': () => ({ created: { draft: { id: 'imported' } }, notCreated: null }),
      'Email/set': () => ({}),
    });
    expect(await new MailApi(server.client, 'a1').importDraft(RAW, 'drafts', 'old')).toBe('imported');
    expect(server.uploads).toHaveLength(1);
    expect(server.calls.map((call) => call.name)).toEqual(['Email/import', 'Email/set']);
    expect(server.calls[0]?.args['emails']).toEqual({
      draft: { blobId: 'blob-1', mailboxIds: { drafts: true }, keywords: { $draft: true, $seen: true } },
    });
    expect(server.calls[1]?.args['destroy']).toEqual(['old']);
  });

  it('imports a draft that replaces nothing', async () => {
    const server = scriptedServer({ 'Email/import': () => ({ created: { draft: { id: 'imported' } } }) });
    expect(await new MailApi(server.client, 'a1').importDraft(RAW, 'drafts')).toBe('imported');
    expect(server.calls.map((call) => call.name)).toEqual(['Email/import']);
  });

  it('names the reason when the server does not import the draft', async () => {
    const refused = scriptedServer({
      'Email/import': () => ({ created: null, notCreated: { draft: { type: 'tooLarge' } } }),
    });
    await expect(new MailApi(refused.client, 'a1').importDraft(RAW, 'drafts')).rejects.toThrow(
      'Draft not saved: tooLarge',
    );
    const silent = scriptedServer({ 'Email/import': () => ({ created: null, notCreated: null }) });
    await expect(new MailApi(silent.client, 'a1').importDraft(RAW, 'drafts')).rejects.toThrow(
      'Draft not saved: unknown',
    );
  });
});

describe('sending', () => {
  const options = {
    emailId: 'e1',
    identityId: 'i1',
    draftsMailboxId: 'drafts',
    sentMailboxId: 'sent',
  };

  it('sends the envelope of a message that is released at once, so that hidden recipients get it', async () => {
    const server = scriptedServer({
      'EmailSubmission/set': () => ({ created: { submission: { id: 's1' } } }),
    });
    const id = await new MailApi(server.client, 'a1').submit({
      ...options,
      envelope: { from: 'jan@example.com', recipients: ['anna@example.com', 'ukryty@example.com'] },
    });
    expect(id).toBe('s1');
    const created = server.calls[0]?.args['create'] as { submission: { envelope: unknown } };
    expect(created.submission.envelope).toEqual({
      mailFrom: { email: 'jan@example.com', parameters: null },
      rcptTo: [
        { email: 'anna@example.com', parameters: null },
        { email: 'ukryty@example.com', parameters: null },
      ],
    });
  });

  it('names the reason when the message is not submitted', async () => {
    const refused = scriptedServer({
      'EmailSubmission/set': () => ({ notCreated: { submission: { type: 'forbiddenFrom' } } }),
    });
    await expect(new MailApi(refused.client, 'a1').submit(options)).rejects.toThrow(
      'Message not submitted: forbiddenFrom',
    );
    const silent = scriptedServer({ 'EmailSubmission/set': () => ({}) });
    await expect(new MailApi(silent.client, 'a1').submit(options)).rejects.toThrow(
      'Message not submitted: unknown',
    );
  });
});

describe('lists and folders', () => {
  it('pages through all messages when no filter is given', async () => {
    const server = scriptedServer({
      'Email/query': () => ({ ids: [], total: 0 }),
      'Email/get': () => ({ state: 's', list: [] }),
    });
    await new MailApi(server.client, 'a1').page({ limit: 10 });
    expect(server.calls[0]?.args).toMatchObject({
      filter: null,
      position: 0,
      limit: 10,
      collapseThreads: false,
    });
  });

  it('reports a folder change the server refused without a description', async () => {
    const server = scriptedServer({
      'Mailbox/set': () => ({ notUpdated: { m1: { type: 'invalidProperties' } } }),
    });
    const error = await new MailApi(server.client, 'a1')
      .renameMailbox('m1', 'Dom')
      .catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(MailboxError);
    expect(error).toMatchObject({ type: 'invalidProperties', description: null });
    expect((error as Error).message).toBe('Folder not changed: invalidProperties');
  });

  it('creates an identity without an address as one with an empty address', async () => {
    const server = scriptedServer({ 'Identity/set': () => ({ created: { identity: { id: 'i9' } } }) });
    await new MailApi(server.client, 'a1').saveIdentity({
      name: 'Jan',
      replyTo: null,
      bcc: null,
      textSignature: '',
      htmlSignature: '',
    });
    expect(server.calls[0]?.args['create']).toMatchObject({ identity: { email: '' } });
  });
});

describe('the source of a message and failing requests', () => {
  function plainServer(answer: (url: string) => Response, urls: string[] = []) {
    return new JmapClient({
      sessionUrl: 'https://mail.example.com/.well-known/jmap',
      fetch: (input) => {
        const url = String(input);
        urls.push(url);
        return Promise.resolve(url.endsWith('/.well-known/jmap') ? Response.json(session()) : answer(url));
      },
      authorization: () => Promise.resolve('Bearer t'),
    });
  }

  it('downloads the source as an RFC 822 message', async () => {
    const urls: string[] = [];
    const client = plainServer(() => new Response('Subject: Hi\r\n\r\nBody'), urls);
    const response = await new MailApi(client, 'a1').rawMessage('blob-9', 'original.eml');
    expect(await response.text()).toBe('Subject: Hi\r\n\r\nBody');
    expect(urls[1]).toBe(
      'https://mail.example.com/jmap/download/a1/blob-9/original.eml?accept=message%2Frfc822',
    );
  });

  it('reports a refused download by the problem the server named', async () => {
    const client = plainServer(
      () => new Response('{"type":"notFound","detail":"Brak wiadomości"}', { status: 404 }),
    );
    const error = await new MailApi(client, 'a1').rawMessage('x', 'a.eml').catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(JmapRequestError);
    expect(error).toMatchObject({ status: 404, type: 'notFound', detail: 'Brak wiadomości' });
  });

  it('reports a failure whose body cannot be read by its status alone', async () => {
    const unreadable = {
      ok: false,
      status: 503,
      text: () => Promise.reject(new Error('reset')),
    } as unknown as Response;
    const client = plainServer(() => unreadable);
    await expect(client.call('Mailbox/get', {})).rejects.toMatchObject({
      status: 503,
      type: 'http503',
      detail: null,
    });
  });

  it('names the description of a method error', async () => {
    const client = plainServer(() =>
      Response.json({
        methodResponses: [['error', { type: 'forbidden', description: 'Nie wolno' }, 'c0']],
        sessionState: 's1',
      }),
    );
    const error = await client.call('Mailbox/get', {}).catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(JmapMethodError);
    expect(error).toMatchObject({ method: 'Mailbox/get', type: 'forbidden', description: 'Nie wolno' });
  });

  it('keeps an unknown variable of a URL template as it is', () => {
    expect(expandTemplate('https://x/{accountId}/{other}', { accountId: 'a b' })).toBe(
      'https://x/a%20b/{other}',
    );
  });

  it('uploads with a signal that lets the caller cancel', async () => {
    const server = scriptedServer({});
    const result = await server.client.upload(
      'a1',
      new Uint8Array([1, 2, 3]),
      'application/octet-stream',
      new AbortController().signal,
    );
    expect(result).toMatchObject({ blobId: 'blob-1', size: 3 });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
