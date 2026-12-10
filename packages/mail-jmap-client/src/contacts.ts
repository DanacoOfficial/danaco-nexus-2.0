// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/contacts.ts
// Responsibility:   Implements contacts.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { JmapClient } from './client.ts';
import {
  CAPABILITIES,
  type ChangesResponse,
  type GetResponse,
  type Id,
  type QueryResponse,
  type SetError,
  type SetResponse,
} from './types.ts';

/** JMAP for Contacts (RFC 9610) address book. */
export interface AddressBook {
  id: Id;
  name: string;
  description?: string | null;
  isDefault: boolean;
  isSubscribed: boolean;
  sortOrder: number;
}

export type NameComponentKind =
  'given' | 'given2' | 'surname' | 'surname2' | 'title' | 'credential' | 'generation' | 'separator';

export interface AddressComponent {
  kind: 'name' | 'number' | 'locality' | 'region' | 'postcode' | 'country' | 'postOfficeBox' | 'apartment';
  value: string;
}

export interface PostalAddress {
  '@type'?: 'Address';
  components?: AddressComponent[];
  full?: string;
  countryCode?: string;
  contexts?: Record<string, true>;
}

/** The parts of a JSContact card (RFC 9553) Nexus clients read and write. */
export interface ContactCard {
  id: Id;
  uid?: string;
  addressBookIds: Record<Id, true>;
  kind?: 'individual' | 'group' | 'org' | 'location' | 'device' | 'application';
  name?: { full?: string; components?: { kind: NameComponentKind; value: string }[] } | null;
  nicknames?: Record<string, { name: string }> | null;
  emails?: Record<string, { address: string; label?: string; contexts?: Record<string, true> }> | null;
  phones?: Record<string, { number: string; label?: string; contexts?: Record<string, true> }> | null;
  addresses?: Record<string, PostalAddress> | null;
  organizations?: Record<string, { name?: string; units?: { name: string }[] }> | null;
  titles?: Record<string, { name: string; kind?: 'title' | 'role' }> | null;
  anniversaries?: Record<
    string,
    { kind: 'birth' | 'death' | 'wedding' | 'other'; date: { year?: number; month?: number; day?: number } }
  > | null;
  onlineServices?: Record<string, { service?: string; uri?: string; user?: string }> | null;
  media?: Record<string, { kind: 'photo' | 'logo' | 'sound'; uri: string; mediaType?: string }> | null;
  notes?: Record<string, { note: string }> | null;
  /** Members of a group card, by the `uid` of each member card. */
  members?: Record<string, true> | null;
  updated?: string | null;
}

export type ContactInput = Omit<ContactCard, 'id'>;

export interface ContactChangeSet {
  create?: Record<string, ContactInput>;
  update?: Record<Id, Record<string, unknown>>;
  destroy?: Id[];
}

export interface ContactSetOutcome {
  created: Record<string, Id>;
  failures: Record<string, SetError>;
}

const USING = [CAPABILITIES.core, CAPABILITIES.contacts];
const SCAN_LIMIT = 5000;

/** Name shown for a card: its full name, else its first address. */
export function contactName(card: Pick<ContactCard, 'name' | 'emails'>): string {
  return card.name?.full ?? Object.values(card.emails ?? {})[0]?.address ?? '';
}

/** Address book and contact card operations; each method is one JMAP request. */
export class ContactsApi {
  constructor(
    private readonly client: JmapClient,
    readonly accountId: Id,
  ) {}

  static async open(client: JmapClient): Promise<ContactsApi> {
    return new ContactsApi(client, await client.accountId(CAPABILITIES.contacts));
  }

  async addressBooks(): Promise<AddressBook[]> {
    return (await this.addressBookList()).list;
  }

  addressBookList(): Promise<GetResponse<AddressBook>> {
    return this.client.call<GetResponse<AddressBook>>(
      'AddressBook/get',
      { accountId: this.accountId, ids: null },
      USING,
    );
  }

  addressBookChanges(sinceState: string): Promise<ChangesResponse> {
    return this.client.call('AddressBook/changes', { accountId: this.accountId, sinceState }, USING);
  }

  async createAddressBook(name: string): Promise<Id> {
    const response = await this.client.call<SetResponse<AddressBook>>(
      'AddressBook/set',
      { accountId: this.accountId, create: { book: { name } } },
      USING,
    );
    const failure = response.notCreated?.['book'];
    if (failure) throw new Error(failure.description ?? failure.type);
    return (response.created?.['book'] as { id: Id }).id;
  }

  async renameAddressBook(id: Id, name: string): Promise<void> {
    const response = await this.client.call<SetResponse<AddressBook>>(
      'AddressBook/set',
      { accountId: this.accountId, update: { [id]: { name } } },
      USING,
    );
    const failure = response.notUpdated?.[id];
    if (failure) throw new Error(failure.description ?? failure.type);
  }

  async removeAddressBook(id: Id, withCards = true): Promise<void> {
    const response = await this.client.call<SetResponse<AddressBook>>(
      'AddressBook/set',
      {
        accountId: this.accountId,
        destroy: [id],
        ...(withCards ? { onDestroyRemoveContents: true } : {}),
      },
      USING,
    );
    const failure = response.notDestroyed?.[id];
    if (failure) throw new Error(failure.description ?? failure.type);
  }

  /** Every card of the account with the state that `cardChanges` continues from. */
  async allCards(limit = SCAN_LIMIT): Promise<GetResponse<ContactCard>> {
    const batch = this.client.batch();
    const query = batch.call<QueryResponse>(
      'ContactCard/query',
      { accountId: this.accountId, filter: null, limit },
      USING,
    );
    const cards = batch.call<GetResponse<ContactCard>>(
      'ContactCard/get',
      { accountId: this.accountId, '#ids': query.ref('/ids') },
      USING,
    );
    await batch.send();
    return cards.result();
  }

  cardChanges(sinceState: string, maxChanges = 500): Promise<ChangesResponse> {
    return this.client.call(
      'ContactCard/changes',
      { accountId: this.accountId, sinceState, maxChanges },
      USING,
    );
  }

  cardsById(ids: readonly Id[]): Promise<GetResponse<ContactCard>> {
    return this.client.call('ContactCard/get', { accountId: this.accountId, ids }, USING);
  }

  /**
   * Cards whose name or an address contains the typed text, sorted by name. Stalwart's text filter
   * matches whole words only and sorts by no name property, so a prefix typed in a recipient field
   * is matched here over the address book (fetched in one request, up to `scan` cards).
   */
  async search(text: string, limit = 20, scan = 1000): Promise<ContactCard[]> {
    const cards = (await this.allCards(scan)).list;
    const needle = text.toLowerCase();
    return cards
      .filter((card) =>
        [card.name?.full ?? '', ...Object.values(card.emails ?? {}).map((entry) => entry.address)].some(
          (value) => value.toLowerCase().includes(needle),
        ),
      )
      .sort((a, b) => contactName(a).localeCompare(contactName(b)))
      .slice(0, limit);
  }

  async save(card: ContactInput, id?: Id): Promise<Id> {
    const response = await this.client.call<SetResponse<ContactCard>>(
      'ContactCard/set',
      id
        ? { accountId: this.accountId, update: { [id]: card } }
        : { accountId: this.accountId, create: { card } },
      USING,
    );
    const failure = id ? response.notUpdated?.[id] : response.notCreated?.['card'];
    if (failure) throw new Error(failure.description ?? failure.type);
    return id ?? (response.created?.['card'] as { id: Id }).id;
  }

  async setCards(changes: ContactChangeSet): Promise<ContactSetOutcome> {
    const response = await this.client.call<SetResponse<ContactCard>>(
      'ContactCard/set',
      { accountId: this.accountId, ...changes },
      USING,
    );
    return {
      created: Object.fromEntries(
        Object.entries(response.created ?? {}).map(([key, value]) => [key, value.id]),
      ),
      failures: { ...response.notCreated, ...response.notUpdated, ...response.notDestroyed },
    };
  }

  async remove(id: Id): Promise<void> {
    const response = await this.client.call<SetResponse<ContactCard>>(
      'ContactCard/set',
      { accountId: this.accountId, destroy: [id] },
      USING,
    );
    const failure = response.notDestroyed?.[id];
    if (failure) throw new Error(failure.description ?? failure.type);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
