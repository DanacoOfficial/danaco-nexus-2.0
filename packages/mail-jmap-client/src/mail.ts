// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/mail.ts
// Responsibility:   Implements mail.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { JmapClient } from './client.ts';
import { type DraftInput, draftObject } from './draft.ts';
import {
  CAPABILITIES,
  type ChangesResponse,
  type Comparator,
  type Email,
  type EmailAddress,
  type EmailFilterCondition,
  type EmailSubmission,
  type Filter,
  type GetResponse,
  type Id,
  type Identity,
  type Mailbox,
  type QueryResponse,
  type SetResponse,
  type SieveScript,
  type Thread,
  type VacationResponse,
} from './types.ts';

/** Properties a message list needs; bodies are fetched only when a message is opened. */
export const LIST_PROPERTIES = [
  'id',
  'threadId',
  'mailboxIds',
  'keywords',
  'size',
  'receivedAt',
  'from',
  'to',
  'subject',
  'preview',
  'hasAttachment',
] as const;

export const READER_PROPERTIES = [
  ...LIST_PROPERTIES,
  'blobId',
  'messageId',
  'inReplyTo',
  'references',
  'sender',
  'cc',
  'bcc',
  'replyTo',
  'sentAt',
  'bodyValues',
  'textBody',
  'htmlBody',
  'attachments',
  'bodyStructure',
  'header:Content-Type:asText',
  'header:Autocrypt:asText',
  'header:Authentication-Results:asText:all',
  'header:Disposition-Notification-To:asText',
  'header:Importance:asText',
  'header:X-Priority:asText',
] as const;

const SUBMIT = [CAPABILITIES.mail, CAPABILITIES.submission];

/** The server refused a folder change; `type` is its reason, for example `mailboxHasEmail` or `invalidProperties`. */
export class MailboxError extends Error {
  constructor(
    readonly type: string,
    readonly description: string | null,
  ) {
    super(`Folder not changed: ${type}${description ? ` (${description})` : ''}`);
    this.name = 'MailboxError';
  }
}

export interface PageRequest {
  filter?: Filter<EmailFilterCondition>;
  sort?: Comparator[];
  position?: number;
  limit: number;
  collapseThreads?: boolean;
}

/**
 * Mail operations of RFC 8621 used by Nexus clients. Each method is one HTTP request; queries that
 * need several calls chain them with result references so the list arrives in one round trip.
 */
export class MailApi {
  constructor(
    private readonly client: JmapClient,
    readonly accountId: Id,
  ) {}

  static async open(client: JmapClient): Promise<MailApi> {
    return new MailApi(client, await client.accountId(CAPABILITIES.mail));
  }

  async mailboxes(): Promise<GetResponse<Mailbox>> {
    return this.client.call('Mailbox/get', { accountId: this.accountId, ids: null });
  }

  async mailboxChanges(sinceState: string): Promise<ChangesResponse> {
    return this.client.call('Mailbox/changes', { accountId: this.accountId, sinceState });
  }

  async setMailboxes(changes: {
    create?: Record<string, Partial<Mailbox>>;
    update?: Record<Id, Partial<Mailbox>>;
    destroy?: Id[];
    onDestroyRemoveEmails?: boolean;
  }): Promise<SetResponse<Mailbox>> {
    return this.client.call('Mailbox/set', { accountId: this.accountId, ...changes });
  }

  private async changeMailboxes(
    changes: Parameters<MailApi['setMailboxes']>[0],
    key: string,
  ): Promise<Partial<Mailbox> & { id: Id }> {
    const result = await this.setMailboxes(changes);
    const failure = result.notCreated?.[key] ?? result.notUpdated?.[key] ?? result.notDestroyed?.[key];
    if (failure) throw new MailboxError(failure.type, failure.description ?? null);
    return result.created?.[key] ?? { id: key };
  }

  /** Creates a folder under `parentId` (null for the top level) and returns its id. */
  async createMailbox(name: string, parentId: Id | null): Promise<Id> {
    const created = await this.changeMailboxes({ create: { folder: { name, parentId } } }, 'folder');
    return created.id;
  }

  async renameMailbox(id: Id, name: string): Promise<void> {
    await this.changeMailboxes({ update: { [id]: { name } } }, id);
  }

  async moveMailbox(id: Id, parentId: Id | null): Promise<void> {
    await this.changeMailboxes({ update: { [id]: { parentId } } }, id);
  }

  async setSubscribed(id: Id, subscribed: boolean): Promise<void> {
    await this.changeMailboxes({ update: { [id]: { isSubscribed: subscribed } } }, id);
  }

  /** Deletes a folder; its messages go along only when `withMessages` is set (otherwise the server refuses a non-empty one). */
  async destroyMailbox(id: Id, withMessages: boolean): Promise<void> {
    await this.changeMailboxes({ destroy: [id], onDestroyRemoveEmails: withMessages }, id);
  }

  /** A page of the message list with its metadata, in one request (query + get by reference). */
  async page(request: PageRequest): Promise<{ query: QueryResponse; emails: GetResponse<Email> }> {
    const batch = this.client.batch();
    const query = batch.call<QueryResponse>('Email/query', {
      accountId: this.accountId,
      filter: request.filter ?? null,
      sort: request.sort ?? [{ property: 'receivedAt', isAscending: false }],
      position: request.position ?? 0,
      limit: request.limit,
      collapseThreads: request.collapseThreads ?? false,
      calculateTotal: true,
    });
    const emails = batch.call<GetResponse<Email>>('Email/get', {
      accountId: this.accountId,
      '#ids': query.ref('/ids'),
      properties: LIST_PROPERTIES,
    });
    await batch.send();
    return { query: query.result(), emails: emails.result() };
  }

  async emails(
    ids: readonly Id[],
    properties: readonly string[] = READER_PROPERTIES,
  ): Promise<GetResponse<Email>> {
    return this.client.call('Email/get', {
      accountId: this.accountId,
      ids,
      properties,
      fetchHTMLBodyValues: true,
      fetchTextBodyValues: true,
      maxBodyValueBytes: 1_048_576,
    });
  }

  async emailChanges(sinceState: string, maxChanges = 500): Promise<ChangesResponse> {
    return this.client.call('Email/changes', { accountId: this.accountId, sinceState, maxChanges });
  }

  /** Ids of the messages matching a filter (up to `limit`), for actions on a whole folder or search. */
  async queryIds(filter: Filter<EmailFilterCondition> | undefined, limit: number): Promise<Id[]> {
    const result = await this.client.call<QueryResponse>('Email/query', {
      accountId: this.accountId,
      filter: filter ?? null,
      sort: [{ property: 'receivedAt', isAscending: false }],
      limit,
    });
    return result.ids;
  }

  /** The message as received (RFC 5322 source), for "show source" and `.eml` download. */
  async rawMessage(blobId: Id, name: string): Promise<Response> {
    return this.client.download(this.accountId, blobId, name, 'message/rfc822');
  }

  /** Download URL of the message source; the browser saves it under `name`. */
  async rawMessageUrl(blobId: Id, name: string): Promise<string> {
    return this.client.downloadUrl(this.accountId, blobId, name, 'message/rfc822');
  }

  /** Sends a read receipt (MDN, RFC 9007) for a message whose sender asked for one. */
  async sendReadReceipt(emailId: Id, identityId: Id, subject: string, text: string): Promise<void> {
    const result = await this.client.call<{ notSent?: Record<string, { type: string }> | null }>(
      'MDN/send',
      {
        accountId: this.accountId,
        identityId,
        send: {
          receipt: {
            forEmailId: emailId,
            subject,
            textBody: text,
            reportingUA: 'Nexus Mail',
            disposition: { actionMode: 'manual-action', sendingMode: 'mdn-sent-manually', type: 'displayed' },
          },
        },
      },
      [CAPABILITIES.mail, CAPABILITIES.mdn],
    );
    const failure = result.notSent?.['receipt'];
    if (failure) throw new Error(`Read receipt not sent: ${failure.type}`);
  }

  async threads(ids: readonly Id[]): Promise<GetResponse<Thread>> {
    return this.client.call('Thread/get', { accountId: this.accountId, ids });
  }

  /** All messages of a conversation, oldest first, in one request (Thread/get + Email/get by reference). */
  async conversation(threadId: Id): Promise<Email[]> {
    const batch = this.client.batch();
    const thread = batch.call<GetResponse<Thread>>('Thread/get', {
      accountId: this.accountId,
      ids: [threadId],
    });
    const emails = batch.call<GetResponse<Email>>('Email/get', {
      accountId: this.accountId,
      '#ids': thread.ref('/list/*/emailIds'),
      properties: READER_PROPERTIES,
      fetchHTMLBodyValues: true,
      fetchTextBodyValues: true,
      maxBodyValueBytes: 1_048_576,
    });
    await batch.send();
    const order = thread.result().list[0]?.emailIds ?? [];
    const byId = new Map(emails.result().list.map((email) => [email.id, email]));
    return order.flatMap((id) => {
      const email = byId.get(id);
      return email ? [email] : [];
    });
  }

  /** Keyword and mailbox changes use JSON pointer patches so concurrent edits of other keys survive. */
  async updateEmails(update: Record<Id, Record<string, unknown>>): Promise<SetResponse<Email>> {
    return this.client.call('Email/set', { accountId: this.accountId, update });
  }

  async destroyEmails(ids: readonly Id[]): Promise<SetResponse<Email>> {
    return this.client.call('Email/set', { accountId: this.accountId, destroy: ids });
  }

  async identities(): Promise<GetResponse<Identity>> {
    return this.client.call('Identity/get', { accountId: this.accountId, ids: null }, SUBMIT);
  }

  /** Creates (no `id`) or updates an identity: sender name and address, reply-to, Bcc and signatures. */
  async saveIdentity(input: {
    id?: Id;
    name: string;
    email?: string;
    replyTo: EmailAddress[] | null;
    bcc: EmailAddress[] | null;
    textSignature: string;
    htmlSignature: string;
  }): Promise<Id> {
    const { id, email, ...fields } = input;
    const result = await this.client.call<SetResponse<Identity>>(
      'Identity/set',
      {
        accountId: this.accountId,
        ...(id ? { update: { [id]: fields } } : { create: { identity: { ...fields, email: email ?? '' } } }),
      },
      SUBMIT,
    );
    const failure = id ? result.notUpdated?.[id] : result.notCreated?.['identity'];
    if (failure)
      throw new Error(
        `Identity not saved: ${failure.type}${failure.description ? ` (${failure.description})` : ''}`,
      );
    return id ?? result.created?.['identity']?.id ?? '';
  }

  async deleteIdentity(id: Id): Promise<void> {
    const result = await this.client.call<SetResponse<Identity>>(
      'Identity/set',
      { accountId: this.accountId, destroy: [id] },
      SUBMIT,
    );
    const failure = result.notDestroyed?.[id];
    if (failure) throw new Error(`Identity not deleted: ${failure.type}`);
  }

  static draftObject(input: DraftInput, draftsMailboxId: Id): Record<string, unknown> {
    return draftObject(input, draftsMailboxId);
  }

  /**
   * Saves a draft as a new message; the previous version goes only after the new one exists. In one
   * `Email/set` the server destroys `replaces` even when the create fails, losing the draft.
   */
  async saveDraft(input: DraftInput, draftsMailboxId: Id, replaces?: Id): Promise<Id> {
    const result = await this.client.call<SetResponse<Email>>('Email/set', {
      accountId: this.accountId,
      create: { draft: MailApi.draftObject(input, draftsMailboxId) },
    });
    const created = result.created?.['draft'];
    if (!created) throw new Error(`Draft not saved: ${result.notCreated?.['draft']?.type ?? 'unknown'}`);
    if (replaces) {
      await this.client.call<SetResponse<Email>>('Email/set', {
        accountId: this.accountId,
        destroy: [replaces],
      });
    }
    return created.id;
  }

  /**
   * Stores a message that was built as bytes (an encrypted or signed one, whose MIME structure the server must keep as
   * it is) as a draft: the bytes are uploaded and imported (`Email/import`, RFC 8621 §4.8). The previous version of
   * the draft goes only after the new one exists.
   */
  async importDraft(raw: Uint8Array, draftsMailboxId: Id, replaces?: Id): Promise<Id> {
    const { blobId } = await this.client.upload(this.accountId, raw, 'message/rfc822');
    const result = await this.client.call<{
      created: Record<string, { id: Id }> | null;
      notCreated: Record<string, { type: string }> | null;
    }>('Email/import', {
      accountId: this.accountId,
      emails: { draft: { blobId, mailboxIds: { [draftsMailboxId]: true }, keywords: { $draft: true, $seen: true } } },
    });
    const created = result.created?.['draft'];
    if (!created) throw new Error(`Draft not saved: ${result.notCreated?.['draft']?.type ?? 'unknown'}`);
    if (replaces) {
      await this.client.call<SetResponse<Email>>('Email/set', { accountId: this.accountId, destroy: [replaces] });
    }
    return created.id;
  }

  /**
   * Submits a saved draft. `sendAt` holds it in the server queue (SMTP FUTURERELEASE, RFC 4865),
   * which backs "undo send". A chosen time goes as `HOLDUNTIL`, the undo window as `HOLDFOR`
   * seconds counted by the server clock. The draft then moves to Sent without `$draft`.
   */
  async submit(options: {
    emailId: Id;
    identityId: Id;
    draftsMailboxId: Id;
    sentMailboxId: Id;
    sendAt?: { from: string; recipients: readonly string[] } & ({ at: Date } | { holdForSeconds: number });
    /**
     * The envelope of a send that is released at once: for a message built as bytes the headers do not name the
     * people on Bcc, so without it they would not receive the message.
     */
    envelope?: { from: string; recipients: readonly string[] };
  }): Promise<Id> {
    const submission: Record<string, unknown> = { identityId: options.identityId, emailId: options.emailId };
    if (!options.sendAt && options.envelope) {
      submission['envelope'] = {
        mailFrom: { email: options.envelope.from, parameters: null },
        rcptTo: options.envelope.recipients.map((email) => ({ email, parameters: null })),
      };
    }
    if (options.sendAt) {
      const hold =
        'at' in options.sendAt
          ? { HOLDUNTIL: options.sendAt.at.toISOString() }
          : { HOLDFOR: String(options.sendAt.holdForSeconds) };
      submission['envelope'] = {
        mailFrom: { email: options.sendAt.from, parameters: hold },
        rcptTo: options.sendAt.recipients.map((email) => ({ email, parameters: null })),
      };
    }
    const result = await this.client.call<SetResponse<EmailSubmission>>(
      'EmailSubmission/set',
      {
        accountId: this.accountId,
        create: { submission },
        onSuccessUpdateEmail: {
          '#submission': {
            [`mailboxIds/${options.draftsMailboxId}`]: null,
            [`mailboxIds/${options.sentMailboxId}`]: true,
            'keywords/$draft': null,
          },
        },
      },
      SUBMIT,
    );
    const created = result.created?.['submission'];
    if (!created)
      throw new Error(`Message not submitted: ${result.notCreated?.['submission']?.type ?? 'unknown'}`);
    return created.id;
  }

  async cancelSubmission(submissionId: Id): Promise<boolean> {
    const result = await this.client.call<SetResponse<EmailSubmission>>(
      'EmailSubmission/set',
      { accountId: this.accountId, update: { [submissionId]: { undoStatus: 'canceled' } } },
      SUBMIT,
    );
    return Boolean(result.updated && submissionId in result.updated);
  }

  async vacation(): Promise<VacationResponse | undefined> {
    const result = await this.client.call<GetResponse<VacationResponse>>(
      'VacationResponse/get',
      { accountId: this.accountId, ids: ['singleton'] },
      [CAPABILITIES.mail, CAPABILITIES.vacationResponse],
    );
    return result.list[0];
  }

  /** Uploads a file (attachment, inline image) to the account; the blob is referenced by a draft. */
  async upload(data: Blob, name: string): Promise<{ blobId: Id; type: string; name: string; size: number }> {
    const type = data.type || 'application/octet-stream';
    const result = await this.client.upload(this.accountId, data, type);
    return { blobId: result.blobId, type, name, size: result.size };
  }

  /** Text of the account's Sieve script with the given name (RFC 9661), or null when absent. */
  async sieveScript(name: string): Promise<{ id: Id; content: string } | null> {
    const scripts = await this.client.call<GetResponse<SieveScript>>(
      'SieveScript/get',
      { accountId: this.accountId, ids: null },
      [CAPABILITIES.sieve],
    );
    const script = scripts.list.find((entry) => entry.name === name);
    if (!script) return null;
    const response = await this.client.download(
      this.accountId,
      script.blobId,
      `${name}.siv`,
      'application/sieve',
    );
    return { id: script.id, content: await response.text() };
  }

  /**
   * Stores a Sieve script under a name and makes it the active one: the text is uploaded as a
   * blob, then created or replaced in one SieveScript/set that also activates it.
   */
  async saveSieveScript(name: string, content: string): Promise<void> {
    const { blobId } = await this.client.upload(
      this.accountId,
      new TextEncoder().encode(content),
      'application/sieve',
    );
    const existing = await this.client.call<GetResponse<SieveScript>>(
      'SieveScript/get',
      { accountId: this.accountId, ids: null, properties: ['name'] },
      [CAPABILITIES.sieve],
    );
    const current = existing.list.find((entry) => entry.name === name);
    const result = await this.client.call<SetResponse<SieveScript>>(
      'SieveScript/set',
      {
        accountId: this.accountId,
        ...(current
          ? { update: { [current.id]: { blobId } }, onSuccessActivateScript: current.id }
          : { create: { rules: { name, blobId } }, onSuccessActivateScript: '#rules' }),
      },
      [CAPABILITIES.sieve],
    );
    const failure = current ? result.notUpdated?.[current.id] : result.notCreated?.['rules'];
    if (failure)
      throw new Error(
        `Sieve script not saved: ${failure.type}${failure.description ? ` (${failure.description})` : ''}`,
      );
  }

  async setVacation(patch: Partial<Omit<VacationResponse, 'id'>>): Promise<void> {
    const result = await this.client.call<SetResponse<VacationResponse>>(
      'VacationResponse/set',
      { accountId: this.accountId, update: { singleton: patch } },
      [CAPABILITIES.mail, CAPABILITIES.vacationResponse],
    );
    const failure = result.notUpdated?.['singleton'];
    if (failure) throw new Error(`Vacation response not saved: ${failure.type}`);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
