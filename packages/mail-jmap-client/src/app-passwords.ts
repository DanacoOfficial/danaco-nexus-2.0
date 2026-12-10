// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/app-passwords.ts
// Responsibility:   Implements app-passwords.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { JmapClient } from './client.ts';
import { CAPABILITIES, type GetResponse, type Id, type SetResponse } from './types.ts';

/** Stalwart's management objects over JMAP (`x:…` methods). */
export const STALWART_CAPABILITY = 'urn:stalwart:jmap';

export interface AppPassword {
  id: Id;
  description: string;
  createdAt: string | null;
}

/**
 * App passwords of the signed-in account (Stalwart `x:AppPassword`): mail clients without OpenID Connect
 * (IMAP, POP3, SMTP submission, CalDAV/CardDAV) sign in with the address and such a password, since the
 * account itself has no password on the mail server (the OIDC directory is the default one). The secret
 * is returned once, at creation.
 */
export class AppPasswordsApi {
  constructor(
    private readonly client: JmapClient,
    readonly accountId: Id,
  ) {}

  static async open(client: JmapClient): Promise<AppPasswordsApi> {
    return new AppPasswordsApi(client, await client.accountId(CAPABILITIES.mail));
  }

  async list(): Promise<AppPassword[]> {
    const found = await this.client.call<GetResponse<Record<string, unknown>>>(
      'x:AppPassword/get',
      { accountId: this.accountId, ids: null },
      [STALWART_CAPABILITY],
    );
    return found.list.map((entry) => ({
      id: String(entry['id']),
      description: typeof entry['description'] === 'string' ? entry['description'] : '',
      createdAt: typeof entry['createdAt'] === 'string' ? entry['createdAt'] : null,
    }));
  }

  /** Creates a password for one client, named so the person recognizes it in the list later. */
  async create(description: string): Promise<{ id: Id; secret: string }> {
    const result = await this.client.call<SetResponse<Record<string, unknown>>>(
      'x:AppPassword/set',
      {
        accountId: this.accountId,
        create: {
          new: {
            description: description.trim().slice(0, 100),
            permissions: { '@type': 'Inherit' },
            allowedIps: {},
          },
        },
      },
      [STALWART_CAPABILITY],
    );
    const created = result.created?.['new'];
    const secret = created?.['secret'];
    if (!created || typeof secret !== 'string' || secret.length === 0)
      throw new Error('The mail server did not create the app password');
    return { id: created.id, secret };
  }

  async revoke(id: Id): Promise<void> {
    const result = await this.client.call<SetResponse<Record<string, unknown>>>(
      'x:AppPassword/set',
      { accountId: this.accountId, destroy: [id] },
      [STALWART_CAPABILITY],
    );
    if (result.notDestroyed?.[id]) throw new Error('The mail server did not revoke the app password');
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
