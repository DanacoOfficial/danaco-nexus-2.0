// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/note-format.ts
// Responsibility:   Implements note-format.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
/**
 * A note is an HTML message of the Notes folder. Metadata that has no message property
 * lives in `<meta>` tags of the document, so notes stay readable in any mail client and survive a
 * round trip through IMAP.
 */

export interface NoteLink {
  type: 'message' | 'event';
  /** The Message-ID of a message, or the UID of an event: stable across servers and accounts. */
  ref: string;
  title: string;
}

export interface NoteContent {
  uid: string;
  title: string;
  html: string;
  tags: string[];
  links: NoteLink[];
}

export const PINNED_NOTE_KEYWORD = '$pinned';
const TAG_PREFIX = '$tag-';

const ESCAPES: Record<string, string> = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' };

function escapeAttribute(value: string): string {
  return value.replace(/[&<>"]/g, (character) => ESCAPES[character] ?? character);
}

function unescapeAttribute(value: string): string {
  return value
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&amp;/g, '&');
}

/** Lower-case ASCII slug of a tag, the part of its JMAP keyword; Polish letters are transliterated. */
export function tagSlug(tag: string): string {
  return tag
    .replace(/[łŁ]/g, 'l')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 60);
}

export function tagKeyword(tag: string): string | null {
  const slug = tagSlug(tag);
  return slug ? `${TAG_PREFIX}${slug}` : null;
}

export function tagFromKeyword(keyword: string): string | null {
  return keyword.startsWith(TAG_PREFIX) ? keyword.slice(TAG_PREFIX.length) : null;
}

/** The JMAP keywords of a note: the pin and one keyword per tag, so the server can filter by them. */
export function noteKeywords(tags: readonly string[], pinned: boolean): Record<string, true> {
  const keywords: Record<string, true> = { $seen: true };
  if (pinned) keywords[PINNED_NOTE_KEYWORD] = true;
  for (const tag of tags) {
    const keyword = tagKeyword(tag);
    if (keyword) keywords[keyword] = true;
  }
  return keywords;
}

export function serializeNote(note: NoteContent): string {
  const tags = note.tags.map((tag) => tag.replace(/,/g, ' ').trim()).filter((tag) => tag !== '');
  return [
    '<!doctype html>',
    '<html><head><meta charset="utf-8">',
    `<title>${escapeAttribute(note.title)}</title>`,
    `<meta name="nexus-note-id" content="${escapeAttribute(note.uid)}">`,
    `<meta name="nexus-note-tags" content="${escapeAttribute(tags.join(','))}">`,
    `<meta name="nexus-note-links" content="${escapeAttribute(JSON.stringify(note.links))}">`,
    `</head><body>${note.html}</body></html>`,
  ].join('');
}

function metaContent(document: string, name: string): string | null {
  const match = new RegExp(`<meta\\s+name="${name}"\\s+content="([^"]*)"\\s*/?>`, 'i').exec(document);
  return match?.[1] === undefined ? null : unescapeAttribute(match[1]);
}

function parseLinks(raw: string | null): NoteLink[] {
  if (!raw) return [];
  try {
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) return [];
    return parsed.flatMap((entry: unknown) => {
      const link = entry as Partial<NoteLink> | null;
      return link &&
        (link.type === 'message' || link.type === 'event') &&
        typeof link.ref === 'string' &&
        typeof link.title === 'string'
        ? [{ type: link.type, ref: link.ref, title: link.title }]
        : [];
    });
  } catch {
    return [];
  }
}

/**
 * Reads a note document. A message that was not written by Nexus Mail (an IMAP client's note) has no
 * metadata: it becomes a note with the given fallback id, no tags and its whole HTML as the content.
 */
export function parseNote(document: string, fallbackUid: string, fallbackTitle: string): NoteContent {
  const body = /<body[^>]*>([\s\S]*)<\/body>/i.exec(document)?.[1] ?? document;
  const tags = (metaContent(document, 'nexus-note-tags') ?? '').split(',').filter((tag) => tag !== '');
  return {
    uid: metaContent(document, 'nexus-note-id') ?? fallbackUid,
    title: fallbackTitle,
    html: body,
    tags,
    links: parseLinks(metaContent(document, 'nexus-note-links')),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
