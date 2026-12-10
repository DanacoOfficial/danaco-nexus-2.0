// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/notes.ts
// Responsibility:   Implements notes.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { JmapClient } from './client.ts';
import {
  noteKeywords,
  type NoteContent,
  type NoteLink,
  parseNote,
  PINNED_NOTE_KEYWORD,
  serializeNote,
  tagFromKeyword,
  tagSlug,
} from './note-format.ts';
import {
  CAPABILITIES,
  type ChangesResponse,
  type Email,
  type GetResponse,
  type Id,
  type Mailbox,
  type QueryResponse,
  type SetError,
  type SetResponse,
} from './types.ts';

/** A note: an HTML message in a folder of the Notes tree. `id` is stable, `emailId` changes at every save. */
export interface Note {
  id: string;
  emailId: Id;
  folderId: Id;
  title: string;
  html: string;
  text: string;
  tags: string[];
  pinned: boolean;
  links: NoteLink[];
  updatedAt: string;
}

export interface NoteFolder {
  id: Id;
  name: string;
  parentId: Id | null;
}

export interface NoteDraft {
  id: string;
  title: string;
  html: string;
  text: string;
  tags: string[];
  pinned: boolean;
  links: NoteLink[];
  folderId: Id;
}

export interface NotesSnapshot {
  state: string;
  folders: NoteFolder[];
  notes: Note[];
}

export { type NoteContent, type NoteLink, PINNED_NOTE_KEYWORD, tagFromKeyword } from './note-format.ts';

/** Name of the root folder of notes (the one Apple Notes and Thunderbird use over IMAP). */
export const NOTES_MAILBOX = 'Notes';

const PROPERTIES = [
  'id',
  'mailboxIds',
  'keywords',
  'subject',
  'receivedAt',
  'htmlBody',
  'textBody',
  'bodyValues',
  'preview',
];

function bodyOf(email: Email, parts: 'textBody' | 'htmlBody'): string | null {
  const values = email[parts].map((part) => (part.partId ? email.bodyValues[part.partId]?.value : undefined));
  const joined = values.filter((value): value is string => value !== undefined).join('\n');
  return joined === '' ? null : joined;
}

function toNote(email: Email, folderId: Id): Note {
  const document = bodyOf(email, 'htmlBody') ?? '';
  const content = parseNote(document, email.id, email.subject ?? '');
  const tags = [...content.tags];
  for (const keyword of Object.keys(email.keywords)) {
    const slug = tagFromKeyword(keyword);
    // A tag of the document ("Łódź") and the keyword of the message ("lodz") are the same tag: compare the slugs.
    if (slug && !tags.some((tag) => tagSlug(tag) === slug)) tags.push(slug);
  }
  return {
    id: content.uid,
    emailId: email.id,
    folderId,
    title: content.title,
    html: content.html,
    text: bodyOf(email, 'textBody') ?? email.preview,
    tags,
    pinned: Boolean(email.keywords[PINNED_NOTE_KEYWORD]),
    links: content.links,
    updatedAt: email.receivedAt,
  };
}

/** Notes kept as HTML messages in the Notes folder and its subfolders, created on first use. */
export class NotesApi {
  private root: Id | null = null;

  constructor(
    private readonly client: JmapClient,
    readonly accountId: Id,
  ) {}

  static async open(client: JmapClient): Promise<NotesApi> {
    return new NotesApi(client, await client.accountId(CAPABILITIES.mail));
  }

  private async mailboxes(): Promise<Mailbox[]> {
    const result = await this.client.call<GetResponse<Mailbox>>('Mailbox/get', {
      accountId: this.accountId,
      ids: null,
      properties: ['id', 'name', 'parentId'],
    });
    return result.list;
  }

  /** The Notes folder with all its subfolders; the root is created when the account has none yet. */
  async folders(): Promise<NoteFolder[]> {
    const all = await this.mailboxes();
    let root = all.find((entry) => entry.name === NOTES_MAILBOX && !entry.parentId);
    if (!root) {
      const created = await this.client.call<SetResponse<Mailbox>>('Mailbox/set', {
        accountId: this.accountId,
        create: { notes: { name: NOTES_MAILBOX, parentId: null } },
      });
      const id = created.created?.['notes']?.id;
      if (!id) throw new Error(created.notCreated?.['notes']?.type ?? 'notes folder not created');
      root = { id, name: NOTES_MAILBOX, parentId: null } as Mailbox;
      all.push(root);
    }
    this.root = root.id;
    const inTree = new Set<Id>([root.id]);
    for (let grew = true; grew;) {
      grew = false;
      for (const entry of all)
        if (entry.parentId && inTree.has(entry.parentId) && !inTree.has(entry.id)) {
          inTree.add(entry.id);
          grew = true;
        }
    }
    return all
      .filter((entry) => inTree.has(entry.id))
      .map((entry) => ({ id: entry.id, name: entry.name, parentId: entry.parentId }));
  }

  async createFolder(name: string, parentId?: Id): Promise<Id> {
    if (!parentId && !this.root) await this.folders();
    const root = parentId ?? this.root;
    const response = await this.client.call<SetResponse<Mailbox>>('Mailbox/set', {
      accountId: this.accountId,
      create: { folder: { name, parentId: root } },
    });
    const id = response.created?.['folder']?.id;
    if (!id) throw new Error(response.notCreated?.['folder']?.type ?? 'folder not created');
    return id;
  }

  async renameFolder(id: Id, name: string): Promise<void> {
    const response = await this.client.call<SetResponse<Mailbox>>('Mailbox/set', {
      accountId: this.accountId,
      update: { [id]: { name } },
    });
    NotesApi.check(response.notUpdated?.[id]);
  }

  async removeFolder(id: Id): Promise<void> {
    const response = await this.client.call<SetResponse<Mailbox>>('Mailbox/set', {
      accountId: this.accountId,
      destroy: [id],
      onDestroyRemoveEmails: true,
    });
    NotesApi.check(response.notDestroyed?.[id]);
  }

  private static check(failure: SetError | undefined): void {
    if (failure) throw new Error(failure.description ?? failure.type);
  }

  /** Every note with the state that `changes` continues from. */
  async snapshot(limit = 2000): Promise<NotesSnapshot> {
    const folders = await this.folders();
    const ids = new Set(folders.map((folder) => folder.id));
    const batch = this.client.batch();
    const query = batch.call<QueryResponse>('Email/query', {
      accountId: this.accountId,
      filter: {
        operator: 'OR',
        conditions: [...ids].map((inMailbox) => ({ inMailbox })),
      },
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
    const result = emails.result();
    return { state: result.state, folders, notes: NotesApi.notesOf(result.list, ids) };
  }

  private static notesOf(emails: readonly Email[], folderIds: ReadonlySet<Id>): Note[] {
    return emails.flatMap((email) => {
      const folderId = Object.keys(email.mailboxIds).find((id) => folderIds.has(id));
      return folderId ? [toNote(email, folderId)] : [];
    });
  }

  /** Message ids that changed since a state: all mail, of which only the notes are of interest. */
  changes(sinceState: string): Promise<ChangesResponse> {
    return this.client.call('Email/changes', { accountId: this.accountId, sinceState, maxChanges: 500 });
  }

  /** The notes among the given messages, and the ids of messages that are not notes (gone or elsewhere). */
  async notesAmong(ids: readonly Id[]): Promise<{ notes: Note[]; others: Id[]; state: string }> {
    if (ids.length === 0) return { notes: [], others: [], state: '' };
    const folderIds = new Set((await this.folders()).map((folder) => folder.id));
    const heads = await this.client.call<GetResponse<Email>>('Email/get', {
      accountId: this.accountId,
      ids,
      properties: ['id', 'mailboxIds'],
    });
    const mine = heads.list
      .filter((email) => Object.keys(email.mailboxIds).some((id) => folderIds.has(id)))
      .map((email) => email.id);
    if (mine.length === 0) return { notes: [], others: [...ids], state: heads.state };
    const result = await this.client.call<GetResponse<Email>>('Email/get', {
      accountId: this.accountId,
      ids: mine,
      properties: PROPERTIES,
      fetchTextBodyValues: true,
      fetchHTMLBodyValues: true,
    });
    const notes = NotesApi.notesOf(result.list, folderIds);
    const found = new Set(notes.map((note) => note.emailId));
    return { notes, others: ids.filter((id) => !found.has(id)), state: result.state };
  }

  /**
   * Saves a note. Messages are immutable in JMAP, so a save stores a new message and removes the
   * previous one afterwards: a failed save never loses the old version.
   */
  async save(draft: NoteDraft, replaces?: Id): Promise<Note> {
    const content: NoteContent = {
      uid: draft.id,
      title: draft.title,
      html: draft.html,
      tags: draft.tags,
      links: draft.links,
    };
    const response = await this.client.call<SetResponse<Email>>('Email/set', {
      accountId: this.accountId,
      create: {
        note: {
          mailboxIds: { [draft.folderId]: true },
          keywords: noteKeywords(draft.tags, draft.pinned),
          subject: draft.title,
          bodyValues: { text: { value: draft.text }, html: { value: serializeNote(content) } },
          textBody: [{ partId: 'text', type: 'text/plain' }],
          htmlBody: [{ partId: 'html', type: 'text/html' }],
        },
      },
    });
    const emailId = response.created?.['note']?.id;
    if (!emailId) throw new Error(response.notCreated?.['note']?.type ?? 'note not saved');
    if (replaces) {
      const failure = await this.destroy(replaces);
      if (failure && failure.type !== 'notFound') throw new Error(failure.description ?? failure.type);
    }
    return {
      id: draft.id,
      emailId,
      folderId: draft.folderId,
      title: draft.title,
      html: draft.html,
      text: draft.text,
      tags: draft.tags,
      pinned: draft.pinned,
      links: draft.links,
      updatedAt: new Date().toISOString(),
    };
  }

  async setPinned(emailId: Id, pinned: boolean): Promise<void> {
    await this.patch(emailId, { [`keywords/${PINNED_NOTE_KEYWORD}`]: pinned ? true : null });
  }

  /** A note lives in one folder, so moving it replaces the set of folders. */
  async move(emailId: Id, folderId: Id): Promise<void> {
    await this.patch(emailId, { mailboxIds: { [folderId]: true } });
  }

  private async patch(emailId: Id, patch: Record<string, unknown>): Promise<void> {
    const response = await this.client.call<SetResponse<Email>>('Email/set', {
      accountId: this.accountId,
      update: { [emailId]: patch },
    });
    NotesApi.check(response.notUpdated?.[emailId]);
  }

  private async destroy(id: Id): Promise<SetError | null> {
    const response = await this.client.call<SetResponse<Email>>('Email/set', {
      accountId: this.accountId,
      destroy: [id],
    });
    return response.notDestroyed?.[id] ?? null;
  }

  async remove(emailId: Id): Promise<void> {
    NotesApi.check((await this.destroy(emailId)) ?? undefined);
  }

  /** The id of the message with this Message-ID header, or null; how a note finds a message it links to. */
  async findMessage(messageId: string): Promise<Id | null> {
    const result = await this.client.call<QueryResponse>('Email/query', {
      accountId: this.accountId,
      filter: { header: ['Message-ID', messageId] },
      limit: 1,
    });
    return result.ids[0] ?? null;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
