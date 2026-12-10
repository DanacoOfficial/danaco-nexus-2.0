// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/folder-documents.ts
// Responsibility:   Implements folder-documents.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { JmapClient } from './client.ts';
import {
  type Email,
  type GetResponse,
  type Id,
  type Mailbox,
  type QueryResponse,
  type SetError,
  type SetResponse,
} from './types.ts';

/** A message used as a stored document: the subject is its name, the bodies are its content. */
export interface StoredDocument {
  id: Id;
  name: string;
  text: string;
  html: string | null;
  updatedAt: string;
}

const PROPERTIES = ['id', 'subject', 'receivedAt', 'textBody', 'htmlBody', 'bodyValues', 'preview'];

function bodyOf(email: Email, parts: 'textBody' | 'htmlBody'): string | null {
  const values = email[parts].map((part) => (part.partId ? email.bodyValues[part.partId]?.value : undefined));
  const joined = values.filter((value): value is string => value !== undefined).join('\n');
  return joined === '' ? null : joined;
}

/**
 * Documents kept as messages in one folder of the account, created on first use — the way notes
 * are kept. Every IMAP and JMAP client of the account sees the same documents, and nothing about
 * them lives outside the mailbox.
 */
export class FolderDocuments {
  private folder: Id | null = null;

  constructor(
    private readonly client: JmapClient,
    readonly accountId: Id,
    readonly folderName: string,
  ) {}

  /** The folder, created when the account has none of that name yet. */
  async mailbox(): Promise<Id> {
    if (this.folder) return this.folder;
    const mailboxes = await this.client.call<GetResponse<Mailbox>>('Mailbox/get', {
      accountId: this.accountId,
      ids: null,
      properties: ['id', 'name', 'parentId'],
    });
    const existing = mailboxes.list.find((entry) => entry.name === this.folderName && !entry.parentId);
    if (existing) return (this.folder = existing.id);
    const created = await this.client.call<SetResponse<Mailbox>>('Mailbox/set', {
      accountId: this.accountId,
      create: { folder: { name: this.folderName, parentId: null } },
    });
    const id = created.created?.['folder']?.id;
    if (!id) throw new Error(created.notCreated?.['folder']?.type ?? 'folder not created');
    return (this.folder = id);
  }

  /** Documents, most recently saved first. */
  async list(limit = 200): Promise<StoredDocument[]> {
    const mailboxId = await this.mailbox();
    const batch = this.client.batch();
    const query = batch.call<QueryResponse>('Email/query', {
      accountId: this.accountId,
      filter: { inMailbox: mailboxId },
      sort: [{ property: 'receivedAt', isAscending: false }],
      limit,
    });
    const emails = batch.call<GetResponse<Email>>('Email/get', {
      accountId: this.accountId,
      '#ids': query.ref('/ids'),
      properties: PROPERTIES,
      fetchTextBodyValues: true,
      fetchHTMLBodyValues: true,
    });
    await batch.send();
    return emails.result().list.map((email) => ({
      id: email.id,
      name: email.subject ?? '',
      text: bodyOf(email, 'textBody') ?? email.preview,
      html: bodyOf(email, 'htmlBody'),
      updatedAt: email.receivedAt,
    }));
  }

  /**
   * Stores a document. Messages are immutable in JMAP, so a change stores a new message and removes
   * the previous one afterwards: a failed save never loses the old version.
   */
  async save(document: { name: string; text: string; html?: string | null }, replaces?: Id): Promise<Id> {
    const mailboxId = await this.mailbox();
    const html = document.html ?? null;
    const response = await this.client.call<SetResponse<Email>>('Email/set', {
      accountId: this.accountId,
      create: {
        document: {
          mailboxIds: { [mailboxId]: true },
          keywords: { $seen: true },
          subject: document.name,
          bodyValues: { text: { value: document.text }, ...(html === null ? {} : { html: { value: html } }) },
          textBody: [{ partId: 'text', type: 'text/plain' }],
          ...(html === null ? {} : { htmlBody: [{ partId: 'html', type: 'text/html' }] }),
        },
      },
    });
    const id = response.created?.['document']?.id;
    if (!id) throw new Error(response.notCreated?.['document']?.type ?? 'document not saved');
    // A previous version already gone elsewhere does not turn a saved document into an error.
    if (replaces) {
      const failure = await this.destroy(replaces);
      if (failure && failure.type !== 'notFound') throw new Error(failure.description ?? failure.type);
    }
    return id;
  }

  private async destroy(id: Id): Promise<SetError | null> {
    const response = await this.client.call<SetResponse<Email>>('Email/set', {
      accountId: this.accountId,
      destroy: [id],
    });
    return response.notDestroyed?.[id] ?? null;
  }

  async remove(id: Id): Promise<void> {
    const failure = await this.destroy(id);
    if (failure) throw new Error(failure.description ?? failure.type);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
