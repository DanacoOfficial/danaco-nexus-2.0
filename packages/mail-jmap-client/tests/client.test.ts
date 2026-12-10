// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/client.test.ts
// Responsibility:   Implements client.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { bearer, expandTemplate, JmapClient } from '../src/client.ts';
import { JmapMethodError, JmapNetworkError, JmapRequestError } from '../src/errors.ts';
import { MailApi } from '../src/mail.ts';
import { EventStreamParser, reconnectDelay, subscribe } from '../src/push.ts';
import { CAPABILITIES, type Session } from '../src/types.ts';

const SESSION: Session = {
  capabilities: {
    [CAPABILITIES.core]: {
      maxSizeUpload: 50_000_000,
      maxConcurrentUpload: 4,
      maxSizeRequest: 10_000_000,
      maxConcurrentRequests: 4,
      maxCallsInRequest: 16,
      maxObjectsInGet: 500,
      maxObjectsInSet: 500,
      collationAlgorithms: [],
    },
  },
  accounts: { a1: { name: 'jan@example.com', isPersonal: true, isReadOnly: false, accountCapabilities: {} } },
  primaryAccounts: { [CAPABILITIES.mail]: 'a1', [CAPABILITIES.submission]: 'a1' },
  username: 'jan@example.com',
  apiUrl: 'https://mail.example.com/jmap/',
  downloadUrl: 'https://mail.example.com/jmap/download/{accountId}/{blobId}/{name}?accept={type}',
  uploadUrl: 'https://mail.example.com/jmap/upload/{accountId}/',
  eventSourceUrl:
    'https://mail.example.com/jmap/eventsource/?types={types}&closeafter={closeafter}&ping={ping}',
  state: 's1',
};

type Handler = (
  url: string,
  init: RequestInit & { headers: Record<string, string> },
) => Response | Promise<Response>;

/** Scripted JMAP server: answers the session resource and routes API calls to per-method handlers. */
function server(
  methods: Record<string, (args: Record<string, unknown>) => Record<string, unknown>>,
  extra: Handler | null = null,
) {
  const requests: { url: string; body: unknown; authorization: string | undefined }[] = [];
  let sessionState = 's1';
  const fetchImpl = async (input: RequestInfo | URL, init: RequestInit = {}) => {
    const url = String(input);
    const headers = (init.headers ?? {}) as Record<string, string>;
    const body = typeof init.body === 'string' ? (JSON.parse(init.body) as unknown) : init.body;
    requests.push({ url, body, authorization: headers['authorization'] });
    if (extra) {
      const answered = await extra(url, { ...init, headers });
      if (answered.status !== 204) return answered;
    }
    if (url.endsWith('/.well-known/jmap')) return Response.json(SESSION);
    const { methodCalls } = body as { methodCalls: [string, Record<string, unknown>, string][] };
    const methodResponses = methodCalls.map(([name, args, id]) => {
      const handler = methods[name];
      return handler ? [name, handler(args), id] : ['error', { type: 'unknownMethod' }, id];
    });
    return Response.json({ methodResponses, sessionState });
  };
  return {
    fetch: fetchImpl,
    requests,
    setSessionState: (state: string) => {
      sessionState = state;
    },
  };
}

function client(fetchImpl: typeof fetch, tokens: string[] = ['t1', 't2']) {
  const issued: boolean[] = [];
  return {
    client: new JmapClient({
      sessionUrl: 'https://mail.example.com/.well-known/jmap',
      fetch: fetchImpl,
      authorization: bearer((forceRefresh) => {
        issued.push(forceRefresh);
        return Promise.resolve(tokens[Math.min(issued.length - 1, tokens.length - 1)]!);
      }),
    }),
    issued,
  };
}

describe('JMAP client', () => {
  it('discovers the session once and sends batched calls with result references', async () => {
    const fake = server({
      'Email/query': () => ({
        ids: ['e1', 'e2'],
        queryState: 'q1',
        position: 0,
        canCalculateChanges: true,
        total: 2,
      }),
      'Email/get': (args) => ({
        list: [{ id: 'e1' }, { id: 'e2' }],
        state: 'st',
        notFound: [],
        echo: args['#ids'],
      }),
    });
    const { client: jmap } = client(fake.fetch);
    const mail = await MailApi.open(jmap);
    expect(mail.accountId).toBe('a1');
    const page = await mail.page({ limit: 50, filter: { inMailbox: 'inbox' } });
    expect(page.query.ids).toEqual(['e1', 'e2']);
    expect((page.emails as unknown as { echo: unknown }).echo).toEqual({
      resultOf: 'c0',
      name: 'Email/query',
      path: '/ids',
    });
    expect(fake.requests.filter((request) => request.url.endsWith('/.well-known/jmap'))).toHaveLength(1);
    const api = fake.requests.at(-1)!.body as { using: string[] };
    expect(api.using).toEqual([CAPABILITIES.core, CAPABILITIES.mail]);
  });

  it('reloads the session after its state changed', async () => {
    const fake = server({ 'Mailbox/get': () => ({ list: [], state: 'm1', notFound: [] }) });
    const { client: jmap } = client(fake.fetch);
    const mail = await MailApi.open(jmap);
    fake.setSessionState('s2');
    await mail.mailboxes();
    await mail.mailboxes();
    expect(fake.requests.filter((request) => request.url.endsWith('/.well-known/jmap'))).toHaveLength(2);
  });

  it('refreshes the token once after 401 and reports request-level problems', async () => {
    let unauthorized = true;
    const fake = server({}, (url) => {
      if (url.endsWith('/.well-known/jmap') && unauthorized) {
        unauthorized = false;
        return new Response(null, { status: 401 });
      }
      return new Response(null, { status: 204 });
    });
    const { client: jmap, issued } = client(fake.fetch);
    await jmap.connect();
    expect(issued).toEqual([false, true]);
    expect(fake.requests.map((request) => request.authorization)).toEqual(['Bearer t1', 'Bearer t2']);

    const failing = server({}, () =>
      Response.json(
        { type: 'urn:ietf:params:jmap:error:limit', detail: 'maxCallsInRequest' },
        { status: 400 },
      ),
    );
    const broken = client(failing.fetch).client;
    await expect(broken.connect()).rejects.toMatchObject({
      status: 400,
      type: 'urn:ietf:params:jmap:error:limit',
      detail: 'maxCallsInRequest',
    });
    const html = server({}, () => new Response('<html>', { status: 502 }));
    const error = await client(html.fetch)
      .client.connect()
      .catch((reason: unknown) => reason);
    expect(error).toBeInstanceOf(JmapRequestError);
    expect(error).toMatchObject({ type: 'http502', detail: null, isUnauthorized: false });
    const denied = server({}, () => new Response(null, { status: 401 }));
    await expect(client(denied.fetch).client.connect()).rejects.toMatchObject({ isUnauthorized: true });
  });

  it('wraps network failures and method errors', async () => {
    const offline = (() => Promise.reject(new TypeError('fetch failed'))) as typeof fetch;
    await expect(client(offline).client.connect()).rejects.toBeInstanceOf(JmapNetworkError);
    await expect(client(() => Promise.reject('down')).client.connect()).rejects.toThrow('down');

    const fake = server({ 'Email/changes': () => ({}) });
    const { client: jmap } = client(fake.fetch);
    const error = await jmap.call('Unknown/method', {}).catch((reason: unknown) => reason);
    expect(error).toBeInstanceOf(JmapMethodError);
    expect(error).toMatchObject({ type: 'unknownMethod', requiresResync: false });
    const methodError = new JmapMethodError('Email/changes', 'cannotCalculateChanges', 'too old');
    expect(methodError.requiresResync).toBe(true);
    expect(methodError.message).toContain('too old');
  });

  it('takes the first response of a call that produced implicit follow-up responses', async () => {
    const fake = server({}, (url, init) => {
      if (url.endsWith('/.well-known/jmap')) return new Response(null, { status: 204 });
      const { methodCalls } = JSON.parse(String(init.body)) as { methodCalls: [string, unknown, string][] };
      const id = methodCalls[0]![2];
      return Response.json({
        methodResponses: [
          ['EmailSubmission/set', { created: { submission: { id: 'sub1' } } }, id],
          ['Email/set', { updated: { e1: null } }, id],
        ],
        sessionState: 's1',
      });
    });
    const api = new MailApi(client(fake.fetch).client, 'a1');
    expect(
      await api.submit({ emailId: 'e1', identityId: 'i', draftsMailboxId: 'd', sentMailboxId: 's' }),
    ).toBe('sub1');
  });

  it('reports a missing account and a missing response', async () => {
    const fake = server({});
    const { client: jmap } = client(fake.fetch);
    await expect(jmap.accountId('urn:example:none')).rejects.toMatchObject({ type: 'accountNotFound' });
    const batch = jmap.batch();
    const call = batch.call('Email/get', {});
    expect(() => call.result()).toThrow('noResponse');
    expect(await batch.send()).toEqual({});
  });

  it('uploads blobs and builds download URLs from the session templates', async () => {
    const fake = server({}, (url, init) => {
      if (url.includes('/upload/')) {
        expect(init.headers['content-type']).toBe('image/png');
        return Response.json({ blobId: 'b1', type: 'image/png', size: 3, accountId: 'a1' });
      }
      if (url.includes('/download/'))
        return new Response('png', { status: url.includes('missing') ? 404 : 200 });
      return new Response(null, { status: 204 });
    });
    const { client: jmap } = client(fake.fetch);
    expect(await jmap.upload('a1', new Uint8Array([1, 2, 3]), 'image/png')).toMatchObject({ blobId: 'b1' });
    expect(await jmap.downloadUrl('a1', 'b1', 'zdjęcie 1.png', 'image/png')).toBe(
      'https://mail.example.com/jmap/download/a1/b1/zdj%C4%99cie%201.png?accept=image%2Fpng',
    );
    expect(await (await jmap.download('a1', 'b1', 'x.png', 'image/png')).text()).toBe('png');
    await expect(jmap.download('a1', 'missing', 'x', 'image/png')).rejects.toBeInstanceOf(JmapRequestError);
    const refused = server({}, (url) =>
      url.includes('/upload/') ? new Response(null, { status: 413 }) : new Response(null, { status: 204 }),
    );
    await expect(
      client(refused.fetch).client.upload('a1', new Uint8Array(), 'text/plain'),
    ).rejects.toMatchObject({ status: 413 });
  });

  it('serves every session URL from the session origin when asked', async () => {
    const fake = server({ 'Mailbox/get': () => ({ list: [] }) });
    const jmap = new JmapClient({
      sessionUrl: 'http://127.0.0.1:12080/.well-known/jmap',
      sameOrigin: true,
      fetch: fake.fetch,
      authorization: () => Promise.resolve('Basic eDp5'),
    });
    const session = await jmap.connect();
    expect(session.apiUrl).toBe('http://127.0.0.1:12080/jmap/');
    expect(session.eventSourceUrl.startsWith('http://127.0.0.1:12080/jmap/eventsource/')).toBe(true);
    await jmap.call('Mailbox/get', {});
    expect(fake.requests.at(-1)).toMatchObject({
      url: 'http://127.0.0.1:12080/jmap/',
      authorization: 'Basic eDp5',
    });
  });

  it('sends no credentials through a same-origin backend and adds configured headers', async () => {
    const fake = server({}, (url) =>
      url.endsWith('/.well-known/jmap')
        ? new Response(null, { status: 401 })
        : new Response(null, { status: 204 }),
    );
    const jmap = new JmapClient({
      sessionUrl: 'https://mail.example.com/.well-known/jmap',
      fetch: fake.fetch,
      headers: { 'x-requested-with': 'nexus' },
    });
    await expect(jmap.connect()).rejects.toMatchObject({ isUnauthorized: true });
    expect(fake.requests).toHaveLength(1);
    expect(fake.requests[0]?.authorization).toBeUndefined();
  });

  it('keeps unknown template variables and encodes values', () => {
    expect(expandTemplate('/{a}/{b}', { a: 'x y' })).toBe('/x%20y/{b}');
  });
});

describe('mail operations', () => {
  function mail(methods: Parameters<typeof server>[0]) {
    const fake = server(methods);
    return { api: new MailApi(client(fake.fetch).client, 'a1'), fake };
  }

  it('saves drafts with bodies, recipients and attachments and replaces an older draft', async () => {
    let saved: Record<string, unknown> = {};
    const destroyed: unknown[] = [];
    const { api } = mail({
      'Email/set': (args) => {
        if (args['destroy']) {
          destroyed.push(args['destroy']);
          return { destroyed: args['destroy'] };
        }
        saved = args;
        return { created: { draft: { id: 'd2' } } };
      },
    });
    const id = await api.saveDraft(
      {
        identity: { name: 'Jan', email: 'jan@example.com' },
        to: [{ email: 'anna@example.com' }],
        cc: [{ name: 'Ola', email: 'ola@example.com' }],
        subject: 'Hej',
        textBody: 'Treść',
        htmlBody: '<p>Treść</p>',
        inReplyTo: ['<m@x>'],
        references: ['<m@x>'],
        attachments: [{ blobId: 'b1', type: 'application/pdf', name: 'a.pdf', size: 10 }],
      },
      'drafts',
      'd1',
    );
    expect(id).toBe('d2');
    // The old draft goes in a call of its own, after the new one was created.
    expect(destroyed).toEqual([['d1']]);
    expect(saved['destroy']).toBeUndefined();
    expect(saved).toMatchObject({
      create: {
        draft: {
          mailboxIds: { drafts: true },
          keywords: { $draft: true, $seen: true },
          to: [{ name: null, email: 'anna@example.com' }],
          htmlBody: [{ partId: 'html', type: 'text/html' }],
          attachments: [{ blobId: 'b1', disposition: 'attachment' }],
        },
      },
    });
    const minimal = MailApi.draftObject(
      { identity: { name: 'J', email: 'j@x' }, to: [], subject: '', textBody: '' },
      'drafts',
    );
    expect(minimal).not.toHaveProperty('htmlBody');
    expect(minimal).toMatchObject({ cc: [], bcc: [], attachments: [] });
  });

  it('reports drafts and submissions the server refused', async () => {
    const { api } = mail({
      'Email/set': () => ({ notCreated: { draft: { type: 'overQuota' } } }),
      'EmailSubmission/set': () => ({ notCreated: { submission: { type: 'forbiddenFrom' } } }),
      'VacationResponse/set': () => ({ notUpdated: { singleton: { type: 'invalidProperties' } } }),
    });
    const draft = { identity: { name: 'J', email: 'j@x' }, to: [], subject: '', textBody: '' };
    await expect(api.saveDraft(draft, 'drafts')).rejects.toThrow('overQuota');
    await expect(
      api.submit({ emailId: 'e', identityId: 'i', draftsMailboxId: 'd', sentMailboxId: 's' }),
    ).rejects.toThrow('forbiddenFrom');
    await expect(api.setVacation({ isEnabled: true })).rejects.toThrow('invalidProperties');
    const empty = mail({ 'Email/set': () => ({}), 'EmailSubmission/set': () => ({}) });
    await expect(empty.api.saveDraft(draft, 'drafts')).rejects.toThrow('unknown');
    await expect(
      empty.api.submit({ emailId: 'e', identityId: 'i', draftsMailboxId: 'd', sentMailboxId: 's' }),
    ).rejects.toThrow('unknown');
  });

  it('submits immediately or holds the message until the chosen time, and cancels', async () => {
    const submissions: Record<string, unknown>[] = [];
    const { api, fake } = mail({
      'EmailSubmission/set': (args) => {
        submissions.push(args);
        return args['update'] ? { updated: { sub1: null } } : { created: { submission: { id: 'sub1' } } };
      },
    });
    await api.submit({ emailId: 'e1', identityId: 'i1', draftsMailboxId: 'drafts', sentMailboxId: 'sent' });
    expect(submissions[0]).toMatchObject({
      create: { submission: { identityId: 'i1', emailId: 'e1' } },
      onSuccessUpdateEmail: {
        '#submission': { 'mailboxIds/drafts': null, 'mailboxIds/sent': true, 'keywords/$draft': null },
      },
    });
    await api.submit({
      emailId: 'e1',
      identityId: 'i1',
      draftsMailboxId: 'drafts',
      sentMailboxId: 'sent',
      sendAt: {
        at: new Date('2026-10-01T08:00:00Z'),
        from: 'jan@example.com',
        recipients: ['anna@example.com'],
      },
    });
    expect(submissions[1]).toMatchObject({
      create: {
        submission: {
          envelope: {
            mailFrom: { email: 'jan@example.com', parameters: { HOLDUNTIL: '2026-10-01T08:00:00.000Z' } },
            rcptTo: [{ email: 'anna@example.com', parameters: null }],
          },
        },
      },
    });
    await api.submit({
      emailId: 'e1',
      identityId: 'i1',
      draftsMailboxId: 'drafts',
      sentMailboxId: 'sent',
      sendAt: { holdForSeconds: 10, from: 'jan@example.com', recipients: ['anna@example.com'] },
    });
    expect(submissions[2]).toMatchObject({
      create: {
        submission: {
          envelope: { mailFrom: { email: 'jan@example.com', parameters: { HOLDFOR: '10' } } },
        },
      },
    });
    expect((fake.requests.at(-1)!.body as { using: string[] }).using).toContain(CAPABILITIES.submission);
    expect(await api.cancelSubmission('sub1')).toBe(true);
    const refused = mail({
      'EmailSubmission/set': () => ({ notUpdated: { sub1: { type: 'cannotUnsend' } } }),
    });
    expect(await refused.api.cancelSubmission('sub1')).toBe(false);
  });

  it('reads, creates, replaces and activates the rules Sieve script', async () => {
    const sets: Record<string, unknown>[] = [];
    let scripts: { id: string; name: string; blobId: string; isActive: boolean }[] = [];
    let failure: Record<string, unknown> | null = null;
    const fake = server(
      {
        'SieveScript/get': () => ({ list: scripts }),
        'SieveScript/set': (args) => {
          sets.push(args);
          if (failure) return failure;
          if (args['create']) scripts = [{ id: 's1', name: 'rules', blobId: 'b1', isActive: true }];
          return { created: args['create'] ? { rules: { id: 's1' } } : undefined, updated: { s1: null } };
        },
      },
      (url, init) => {
        if (url.includes('/jmap/upload/')) {
          expect(['application/sieve', 'application/octet-stream']).toContain(init.headers['content-type']);
          return Response.json({ blobId: 'b2', type: 'application/sieve', size: 10 });
        }
        if (url.includes('/jmap/download/')) return new Response('require ["fileinto"];');
        return new Response(null, { status: 204 });
      },
    );
    const api = new MailApi(client(fake.fetch).client, 'a1');
    expect(await api.upload(new Blob(['x']), 'plik.bin')).toEqual({
      blobId: 'b2',
      type: 'application/octet-stream',
      name: 'plik.bin',
      size: 10,
    });
    expect(await api.sieveScript('rules')).toBeNull();
    await api.saveSieveScript('rules', 'require ["fileinto"];');
    expect(sets[0]).toMatchObject({
      create: { rules: { name: 'rules', blobId: 'b2' } },
      onSuccessActivateScript: '#rules',
    });
    expect(await api.sieveScript('rules')).toEqual({ id: 's1', content: 'require ["fileinto"];' });
    await api.saveSieveScript('rules', 'x');
    expect(sets[1]).toMatchObject({ update: { s1: { blobId: 'b2' } }, onSuccessActivateScript: 's1' });
    failure = { notUpdated: { s1: { type: 'invalidScript', description: 'line 1' } } };
    await expect(api.saveSieveScript('rules', 'bad')).rejects.toThrow(
      'Sieve script not saved: invalidScript (line 1)',
    );
    failure = { notUpdated: { s1: { type: 'forbidden' } } };
    await expect(api.saveSieveScript('rules', 'bad')).rejects.toThrow('Sieve script not saved: forbidden');
    scripts = [];
    failure = { notCreated: { rules: { type: 'quotaExceeded' } } };
    await expect(api.saveSieveScript('rules', 'x')).rejects.toThrow('quotaExceeded');
  });

  it('forwards the remaining calls with the account and capabilities', async () => {
    const seen: string[] = [];
    const answer = (name: string) => (args: Record<string, unknown>) => {
      seen.push(`${name}:${String(args['accountId'])}`);
      return name === 'VacationResponse/get'
        ? { list: [{ id: 'singleton', isEnabled: false }] }
        : { list: [] };
    };
    const names = [
      'Mailbox/get',
      'Mailbox/changes',
      'Mailbox/set',
      'Email/get',
      'Email/changes',
      'Thread/get',
      'Email/set',
      'Identity/get',
      'VacationResponse/get',
      'VacationResponse/set',
    ];
    const { api } = mail(Object.fromEntries(names.map((name) => [name, answer(name)])));
    await api.mailboxes();
    await api.mailboxChanges('m1');
    await api.setMailboxes({ create: { n: { name: 'Projekty' } } });
    await api.emails(['e1']);
    await api.emailChanges('s1');
    await api.threads(['t1']);
    await api.updateEmails({ e1: { 'keywords/$seen': true } });
    await api.destroyEmails(['e1']);
    await api.identities();
    expect(await api.vacation()).toMatchObject({ isEnabled: false });
    await api.setVacation({ isEnabled: true });
    expect(seen).toHaveLength(11);
    expect(seen.every((entry) => entry.endsWith(':a1'))).toBe(true);
  });
});

describe('push', () => {
  it('parses event streams split at any position, including CRLF and comments', () => {
    const stream = ': comment\r\nevent: state\r\ndata: {"a":\r\ndata: 1}\r\nid: 7\r\n\r\ndata: plain\n\n\n';
    for (let split = 1; split < stream.length; split += 1) {
      const parser = new EventStreamParser();
      const events = [...parser.feed(stream.slice(0, split)), ...parser.feed(stream.slice(split))];
      expect(events).toEqual([
        { event: 'state', data: '{"a":\n1}', id: '7' },
        { event: 'message', data: 'plain', id: '7' },
      ]);
    }
    const parser = new EventStreamParser();
    expect(parser.feed('event: ping\n\nid: bad\0id\ndata\n\n')).toEqual([
      { event: 'message', data: '', id: null },
    ]);
  });

  it('streams state changes with the bearer token and stops on request', async () => {
    const encoder = new TextEncoder();
    let push: ((chunk: string) => void) | undefined;
    let close: (() => void) | undefined;
    const body = new ReadableStream<Uint8Array>({
      start(controller) {
        push = (chunk) => {
          controller.enqueue(encoder.encode(chunk));
        };
        close = () => {
          controller.close();
        };
      },
    });
    const fake = server({}, (url, init) => {
      if (url.includes('/eventsource/')) {
        expect(url).toContain('types=Email%2CMailbox');
        expect(init.headers['accept']).toBe('text/event-stream');
        return new Response(body, { status: 200 });
      }
      return new Response(null, { status: 204 });
    });
    const changes: unknown[] = [];
    const closed: unknown[] = [];
    const stop = await subscribe(client(fake.fetch).client, {
      types: ['Email', 'Mailbox'],
      onStateChange: (change) => changes.push(change),
      onClose: (error) => closed.push(error),
    });
    push!('event: state\ndata: {"@type":"StateChange","changed":{"a1":{"Email":"s9"}}}\n\n');
    push!('event: state\ndata: {"@type":"Other"}\n\nevent: ping\ndata: {}\n\n');
    close!();
    await new Promise((resolve) => setTimeout(resolve, 10));
    expect(changes).toEqual([{ '@type': 'StateChange', changed: { a1: { Email: 's9' } } }]);
    expect(closed).toEqual([null]);
    stop();
  });

  it('reports refused and failing streams and requests all types with a wildcard', async () => {
    const refused = server({}, (url) =>
      url.includes('/eventsource/')
        ? new Response(null, { status: 403 })
        : new Response(null, { status: 204 }),
    );
    await expect(
      subscribe(client(refused.fetch).client, { types: '*', onStateChange: () => undefined }),
    ).rejects.toThrow('HTTP 403');

    const failing = new ReadableStream<Uint8Array>({
      pull(controller) {
        controller.error(new Error('connection reset'));
      },
    });
    const broken = server({}, (url) =>
      url.includes('/eventsource/')
        ? new Response(failing, { status: 200 })
        : new Response(null, { status: 204 }),
    );
    const closed: unknown[] = [];
    await subscribe(client(broken.fetch).client, {
      types: '*',
      pingSeconds: 30,
      onStateChange: () => undefined,
      onClose: (error) => closed.push(error),
    });
    await new Promise((resolve) => setTimeout(resolve, 10));
    expect(closed[0]).toBeInstanceOf(Error);
    expect(broken.requests.at(-1)!.url).toContain('types=*&closeafter=no&ping=30');

    const silent = server({}, (url) =>
      url.includes('/eventsource/')
        ? new Response(
            new ReadableStream({
              start: (c) => {
                c.close();
              },
            }),
            { status: 200 },
          )
        : new Response(null, { status: 204 }),
    );
    const stop = await subscribe(client(silent.fetch).client, { types: '*', onStateChange: () => undefined });
    stop();
  });

  it('backs off exponentially with jitter up to five minutes', () => {
    expect(reconnectDelay(0, () => 0.999)).toBe(999);
    expect(reconnectDelay(3, () => 0.5)).toBe(4000);
    expect(reconnectDelay(50, () => 1)).toBe(300_000);
    expect(reconnectDelay(1)).toBeLessThan(2000);
  });
});

describe('MailApi.conversation', () => {
  it('returns the messages of a thread in thread order, skipping ones that are gone', async () => {
    const jmap = server({
      'Thread/get': () => ({ list: [{ id: 'T1', emailIds: ['e1', 'e2', 'e3'] }] }),
      'Email/get': (args) => {
        expect(args['#ids']).toEqual({ resultOf: 'c0', name: 'Thread/get', path: '/list/*/emailIds' });
        return { list: [{ id: 'e3' }, { id: 'e1' }] };
      },
    });
    const api = await MailApi.open(client(jmap.fetch).client);
    expect((await api.conversation('T1')).map((email) => email.id)).toEqual(['e1', 'e3']);
  });

  it('is empty when the thread no longer exists', async () => {
    const jmap = server({ 'Thread/get': () => ({ list: [] }), 'Email/get': () => ({ list: [] }) });
    const api = await MailApi.open(client(jmap.fetch).client);
    expect(await api.conversation('T9')).toEqual([]);
  });
});

describe('client edge cases', () => {
  it('reports untyped method errors, keeps unknown template variables and uses the global fetch', async () => {
    const jmap = server({ 'Mailbox/get': () => ({}) });
    const original = globalThis.fetch;
    globalThis.fetch = ((input: RequestInfo | URL, init?: RequestInit) => {
      if (String(input).endsWith('/.well-known/jmap')) return jmap.fetch(input, init);
      return Promise.resolve(Response.json({ methodResponses: [['error', {}, 'c0']], sessionState: 's1' }));
    }) as typeof fetch;
    try {
      const plain = new JmapClient({ sessionUrl: 'https://mail.example.com/.well-known/jmap' });
      const error = await plain.call('Mailbox/get', {}).catch((failure: unknown) => failure);
      expect(error).toBeInstanceOf(JmapMethodError);
      expect((error as JmapMethodError).type).toBe('serverFail');
    } finally {
      globalThis.fetch = original;
    }
    expect(expandTemplate('/d/{accountId}/{blobId}', { accountId: 'a 1' })).toBe('/d/a%201/{blobId}');
  });

  it('keeps no more API requests in flight than the server allows, also when one fails', async () => {
    let inFlight = 0;
    let highest = 0;
    let calls = 0;
    const fake = server({ 'Mailbox/get': () => ({ list: [], state: 'm1', notFound: [] }) }, async (url) => {
      if (url.endsWith('/.well-known/jmap')) return new Response(null, { status: 204 });
      inFlight += 1;
      highest = Math.max(highest, inFlight);
      calls += 1;
      const failing = calls === 3;
      await new Promise((resolve) => setTimeout(resolve, 5));
      inFlight -= 1;
      return failing ? new Response('{}', { status: 500 }) : new Response(null, { status: 204 });
    });
    const { client: jmap } = client(fake.fetch);
    const results = await Promise.allSettled(
      Array.from({ length: 10 }, () => jmap.call('Mailbox/get', { accountId: 'a1' })),
    );
    expect(highest).toBe(SESSION.capabilities[CAPABILITIES.core].maxConcurrentRequests);
    expect(results.filter((result) => result.status === 'fulfilled')).toHaveLength(9);
    expect(results.filter((result) => result.status === 'rejected')).toHaveLength(1);
  });
});

describe('shared accounts', () => {
  it('lists the own account first, then accounts shared with the user', async () => {
    const session = {
      ...SESSION,
      accounts: {
        z1: {
          name: 'zofia@example.com',
          isPersonal: false,
          isReadOnly: false,
          accountCapabilities: { [CAPABILITIES.mail]: {} },
        },
        a1: {
          name: 'jan@example.com',
          isPersonal: true,
          isReadOnly: false,
          accountCapabilities: { [CAPABILITIES.mail]: {} },
        },
        b1: {
          name: 'biuro@example.com',
          isPersonal: false,
          isReadOnly: false,
          accountCapabilities: { [CAPABILITIES.mail]: {} },
        },
        c1: {
          name: 'kalendarz@example.com',
          isPersonal: false,
          isReadOnly: true,
          accountCapabilities: { [CAPABILITIES.calendars]: {} },
        },
      },
    };
    const fetchImpl = (() => Promise.resolve(Response.json(session))) as typeof fetch;
    const jmap = new JmapClient({
      sessionUrl: 'https://mail.example.com/.well-known/jmap',
      fetch: fetchImpl,
    });
    expect((await jmap.accounts()).map((account) => account.id)).toEqual(['a1', 'b1', 'z1']);
    expect(await jmap.accounts(CAPABILITIES.calendars)).toEqual([
      { id: 'c1', name: 'kalendarz@example.com', personal: false },
    ]);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
