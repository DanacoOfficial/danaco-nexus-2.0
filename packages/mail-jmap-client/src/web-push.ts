// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/web-push.ts
// Responsibility:   Implements web-push.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { JmapClient } from './client.ts';
import { CAPABILITIES, type Id, type SetResponse } from './types.ts';

/** A browser push endpoint (`PushSubscription.toJSON()` of the Push API). */
export interface BrowserPushEndpoint {
  endpoint: string;
  keys: { p256dh: string; auth: string };
}

const WEBPUSH_VAPID = 'urn:ietf:params:jmap:webpush-vapid';

/**
 * Registers the browser's push endpoint with the server (JMAP PushSubscription, RFC 8620 §7.2).
 * The server encrypts each notification with the endpoint's keys; subscriptions expire, so a
 * client renews them by calling this again with the same `deviceClientId`.
 */
export class WebPushApi {
  constructor(private readonly client: JmapClient) {}

  /** The server's VAPID key for `pushManager.subscribe`, or null when it offers no Web Push. */
  async applicationServerKey(): Promise<string | null> {
    const session = await this.client.connect();
    const capability = session.capabilities[WEBPUSH_VAPID] as { applicationServerKey?: string } | undefined;
    return capability?.applicationServerKey ?? null;
  }

  async register(
    deviceClientId: string,
    endpoint: BrowserPushEndpoint,
    types: readonly string[] = ['EmailDelivery', 'CalendarEvent'],
  ): Promise<{ id: Id; expires: string | null }> {
    const response = await this.client.call<SetResponse<{ id: Id; expires: string | null }>>(
      'PushSubscription/set',
      {
        create: {
          push: {
            deviceClientId,
            url: endpoint.endpoint,
            keys: endpoint.keys,
            types,
          },
        },
      },
      [CAPABILITIES.core],
    );
    const created = response.created?.['push'] as { id: Id; expires?: string | null } | undefined;
    if (!created) throw new Error(response.notCreated?.['push']?.type ?? 'push subscription not created');
    return { id: created.id, expires: created.expires ?? null };
  }

  /** Confirms the subscription with the code the server pushed to the endpoint. */
  async verify(id: Id, verificationCode: string): Promise<void> {
    const response = await this.client.call<SetResponse<unknown>>(
      'PushSubscription/set',
      { update: { [id]: { verificationCode } } },
      [CAPABILITIES.core],
    );
    const failure = response.notUpdated?.[id];
    if (failure) throw new Error(failure.description ?? failure.type);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
