// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/draft.ts
// Responsibility:   Implements draft.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Id, Identity } from './types.ts';

export interface DraftAddress {
  name?: string | null;
  email: string;
}

export interface DraftAttachment {
  blobId: Id;
  type: string;
  name: string;
  size: number;
}

/** An image shown inside the message body; the HTML refers to it as `cid:<cid>`. */
export interface DraftInlineImage extends DraftAttachment {
  cid: string;
}

export type Importance = 'high' | 'normal' | 'low';

export interface DraftInput {
  identity: Pick<Identity, 'name' | 'email'>;
  to: DraftAddress[];
  cc?: DraftAddress[];
  bcc?: DraftAddress[];
  /** Where replies go when it is not the sender address. */
  replyTo?: DraftAddress[];
  subject: string;
  textBody: string;
  htmlBody?: string;
  inReplyTo?: string[];
  references?: string[];
  attachments?: DraftAttachment[];
  inlineImages?: DraftInlineImage[];
  importance?: Importance;
  /** Asks the recipient's program to confirm reading (Disposition-Notification-To, RFC 8098). */
  readReceipt?: boolean;
  /** Value of an `Autocrypt` header that offers the sender's OpenPGP key to the recipients. */
  autocrypt?: string;
  /** An iCalendar document sent next to the text, for example a proposal of another time for an event. */
  calendar?: string;
}

const X_PRIORITY: Record<Importance, string> = { high: '1', normal: '3', low: '5' };

function address(entry: DraftAddress) {
  return { name: entry.name ?? null, email: entry.email };
}

/** Message headers that have no JMAP property of their own. */
function headers(input: DraftInput): Record<string, string> {
  const result: Record<string, string> = {};
  if (input.importance && input.importance !== 'normal') {
    result['header:Importance:asText'] = input.importance;
    result['header:X-Priority:asText'] = X_PRIORITY[input.importance];
  }
  if (input.readReceipt) result['header:Disposition-Notification-To:asText'] = input.identity.email;
  if (input.autocrypt) result['header:Autocrypt:asText'] = input.autocrypt;
  return result;
}

/**
 * MIME tree for a message with images inside the HTML: the HTML and its images in a
 * `multipart/related`, next to the plain-text alternative, and ordinary attachments around both.
 */
export function bodyStructure(input: DraftInput): Record<string, unknown> {
  const related = {
    type: 'multipart/related',
    subParts: [
      { partId: 'html', type: 'text/html' },
      ...(input.inlineImages ?? []).map((image) => ({
        blobId: image.blobId,
        type: image.type,
        name: image.name,
        cid: image.cid,
        disposition: 'inline',
      })),
    ],
  };
  const alternative = {
    type: 'multipart/alternative',
    subParts: [
      { partId: 'text', type: 'text/plain' },
      ...(input.htmlBody !== undefined ? [related] : []),
      ...(input.calendar !== undefined ? [{ partId: 'calendar', type: 'text/calendar' }] : []),
    ],
  };
  const attachments = input.attachments ?? [];
  if (attachments.length === 0) return alternative;
  return {
    type: 'multipart/mixed',
    subParts: [
      alternative,
      ...attachments.map((attachment) => ({
        blobId: attachment.blobId,
        type: attachment.type,
        name: attachment.name,
        disposition: 'attachment',
      })),
    ],
  };
}

/** The `Email/set` create object of a draft (RFC 8621 §4.6). */
export function draftObject(input: DraftInput, draftsMailboxId: Id): Record<string, unknown> {
  const bodyValues: Record<string, { value: string }> = { text: { value: input.textBody } };
  if (input.htmlBody !== undefined) bodyValues['html'] = { value: input.htmlBody };
  if (input.calendar !== undefined) bodyValues['calendar'] = { value: input.calendar };
  const common = {
    mailboxIds: { [draftsMailboxId]: true },
    keywords: { $draft: true, $seen: true },
    from: [address(input.identity)],
    to: input.to.map(address),
    cc: (input.cc ?? []).map(address),
    bcc: (input.bcc ?? []).map(address),
    ...(input.replyTo?.length ? { replyTo: input.replyTo.map(address) } : {}),
    subject: input.subject,
    ...(input.inReplyTo ? { inReplyTo: input.inReplyTo } : {}),
    ...(input.references ? { references: input.references } : {}),
    ...headers(input),
    bodyValues,
  };
  if (input.calendar !== undefined || (input.htmlBody !== undefined && (input.inlineImages?.length ?? 0) > 0))
    return { ...common, bodyStructure: bodyStructure(input) };
  return {
    ...common,
    textBody: [{ partId: 'text', type: 'text/plain' }],
    ...(input.htmlBody !== undefined ? { htmlBody: [{ partId: 'html', type: 'text/html' }] } : {}),
    attachments: (input.attachments ?? []).map((attachment) => ({
      blobId: attachment.blobId,
      type: attachment.type,
      name: attachment.name,
      size: attachment.size,
      disposition: 'attachment',
    })),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
