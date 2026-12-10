// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/web-push.test.ts
// Responsibility:   Implements web-push.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { JmapClient } from '../src/client.ts';
import { CAPABILITIES } from '../src/types.ts';
import { WebPushApi } from '../src/web-push.ts';

function server(
  capabilities: Record<string, unknown>,
  set: (args: Record<string, unknown>) => Record<string, unknown>,
) {
  const calls: Record<string, unknown>[] = [];
  const fetchImpl = (input: RequestInfo | URL, init: RequestInit = {}) => {
    if (String(input).endsWith('/.well-known/jmap'))
      return Promise.resolve(
        Response.json({
          capabilities: { [CAPABILITIES.core]: {}, ...capabilities },
          accounts: {},
          primaryAccounts: {},
          username: 'jan@example.com',
          apiUrl: 'https://mail.example.com/jmap/',
          downloadUrl: '',
          uploadUrl: '',
          eventSourceUrl: '',
          state: 's1',
        }),
      );
    const body = JSON.parse(init.body as string) as {
      methodCalls: [string, Record<string, unknown>, string][];
    };
    return Promise.resolve(
      Response.json({
        sessionState: 's1',
        methodResponses: body.methodCalls.map(([name, args, id]) => {
          calls.push(args);
          return [name, set(args), id];
        }),
      }),
    );
  };
  return {
    api: new WebPushApi(
      new JmapClient({
        sessionUrl: 'https://mail.example.com/.well-known/jmap',
        fetch: fetchImpl as typeof fetch,
      }),
    ),
    calls,
  };
}

const endpoint = { endpoint: 'https://push.example.com/e/1', keys: { p256dh: 'pk', auth: 'au' } };

describe('WebPushApi', () => {
  it('reads the VAPID key, registers the endpoint and verifies it', async () => {
    const { api, calls } = server(
      { 'urn:ietf:params:jmap:webpush-vapid': { applicationServerKey: 'KEY' } },
      (args) =>
        args['create']
          ? { created: { push: { id: 'p1', expires: '2026-10-07T00:00:00Z' } } }
          : { updated: { p1: null } },
    );
    expect(await api.applicationServerKey()).toBe('KEY');
    expect(await api.register('web-1', endpoint)).toEqual({ id: 'p1', expires: '2026-10-07T00:00:00Z' });
    expect(calls[0]).toEqual({
      create: {
        push: {
          deviceClientId: 'web-1',
          url: endpoint.endpoint,
          keys: endpoint.keys,
          types: ['EmailDelivery', 'CalendarEvent'],
        },
      },
    });
    await api.verify('p1', 'code');
    expect(calls[1]).toEqual({ update: { p1: { verificationCode: 'code' } } });
  });

  it('handles servers without Web Push, missing expiry and refusals', async () => {
    const plain = server({}, () => ({ created: { push: { id: 'p2' } } }));
    expect(await plain.api.applicationServerKey()).toBeNull();
    expect(await plain.api.register('web-1', endpoint, ['Email'])).toEqual({ id: 'p2', expires: null });
    const refusing = server({}, (args) =>
      args['create']
        ? { notCreated: { push: { type: 'forbidden' } } }
        : { notUpdated: { p1: { type: 'invalidProperties', description: 'bad code' } } },
    );
    await expect(refusing.api.register('web-1', endpoint)).rejects.toThrow('forbidden');
    await expect(refusing.api.verify('p1', 'x')).rejects.toThrow('bad code');
    const silent = server({}, () => ({}));
    await expect(silent.api.register('web-1', endpoint)).rejects.toThrow('push subscription not created');
    const bareKey = server({ 'urn:ietf:params:jmap:webpush-vapid': {} }, () => ({
      notUpdated: { p1: { type: 'notFound' } },
    }));
    expect(await bareKey.api.applicationServerKey()).toBeNull();
    await expect(bareKey.api.verify('p1', 'x')).rejects.toThrow('notFound');
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
