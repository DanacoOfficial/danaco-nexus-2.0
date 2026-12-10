// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/principals.ts
// Responsibility:   Implements principals.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { BusyPeriod } from './calendars.ts';
import type { JmapClient } from './client.ts';
import { CAPABILITIES, type GetResponse, type Id, type QueryResponse } from './types.ts';

export type PrincipalType = 'individual' | 'group' | 'resource' | 'location' | 'other';

/** A person, group, room or piece of equipment known to the mail server (RFC 9670 principals). */
export interface DirectoryEntry {
  id: Id;
  type: PrincipalType;
  name: string;
  email: string;
  description?: string | null;
  timeZone?: string | null;
}

const USING = [CAPABILITIES.core, CAPABILITIES.principals];
const AVAILABILITY = [...USING, CAPABILITIES.principalsAvailability];
const PROPERTIES = ['name', 'email', 'type', 'description', 'timeZone'];

/**
 * The organization's address book (global address list), the catalog of rooms and equipment, and
 * free/busy answers. The server limits what is visible to the organization of the signed-in person.
 */
export class PrincipalsApi {
  constructor(
    private readonly client: JmapClient,
    readonly accountId: Id,
  ) {}

  static async open(client: JmapClient): Promise<PrincipalsApi> {
    return new PrincipalsApi(client, await client.accountId(CAPABILITIES.principals));
  }

  /** People and groups whose name or address matches the text; an empty text lists them in name order. */
  async directory(text: string, limit = 50): Promise<DirectoryEntry[]> {
    return this.query({ ...(text ? { text } : {}), type: 'individual' }, limit);
  }

  /** Rooms and equipment, optionally narrowed by a name. */
  async resources(text = '', limit = 100): Promise<DirectoryEntry[]> {
    const [rooms, equipment] = await Promise.all([
      this.query({ ...(text ? { text } : {}), type: 'location' }, limit),
      this.query({ ...(text ? { text } : {}), type: 'resource' }, limit),
    ]);
    return [...rooms, ...equipment].sort((a, b) => a.name.localeCompare(b.name));
  }

  async byIds(ids: readonly Id[]): Promise<DirectoryEntry[]> {
    if (ids.length === 0) return [];
    const result = await this.client.call<GetResponse<DirectoryEntry>>(
      'Principal/get',
      { accountId: this.accountId, ids, properties: PROPERTIES },
      USING,
    );
    return result.list;
  }

  /** The person with this address, or null. */
  async byEmail(email: string): Promise<DirectoryEntry | null> {
    const found = await this.query({ email }, 1);
    return found[0] ?? null;
  }

  private async query(filter: Record<string, string>, limit: number): Promise<DirectoryEntry[]> {
    const batch = this.client.batch();
    const ids = batch.call<QueryResponse>(
      'Principal/query',
      {
        accountId: this.accountId,
        filter,
        sort: [{ property: 'name', isAscending: true }],
        limit,
      },
      USING,
    );
    const entries = batch.call<GetResponse<DirectoryEntry>>(
      'Principal/get',
      { accountId: this.accountId, '#ids': ids.ref('/ids'), properties: PROPERTIES },
      USING,
    );
    await batch.send();
    return entries.result().list;
  }

  /** Busy periods of a person (or room) in a UTC range, without titles or other details. */
  async availability(principalId: Id, utcStart: string, utcEnd: string): Promise<BusyPeriod[]> {
    const result = await this.client.call<{ list: BusyPeriod[] }>(
      'Principal/getAvailability',
      { accountId: this.accountId, id: principalId, utcStart, utcEnd, showDetails: false },
      AVAILABILITY,
    );
    return result.list;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
