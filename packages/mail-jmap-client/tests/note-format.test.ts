// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/note-format.test.ts
// Responsibility:   Implements note-format.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import {
  noteKeywords,
  parseNote,
  serializeNote,
  tagFromKeyword,
  tagKeyword,
  tagSlug,
  type NoteContent,
} from '../src/note-format.ts';

const note: NoteContent = {
  uid: 'u-1',
  title: 'Pomysły "na" <jutro>',
  html: '<h1>Plan</h1><p>a &amp; b</p>',
  tags: ['praca', 'dom, ogród'],
  links: [
    { type: 'message', ref: '<m1@example.com>', title: 'Oferta "A"' },
    { type: 'event', ref: 'uid-9', title: 'Spotkanie' },
  ],
};

describe('note document', () => {
  it('survives a round trip with tags, links and markup', () => {
    const parsed = parseNote(serializeNote(note), 'fallback', note.title);
    expect(parsed.uid).toBe('u-1');
    expect(parsed.html).toBe(note.html);
    expect(parsed.tags).toEqual(['praca', 'dom  ogród']);
    expect(parsed.links).toEqual(note.links);
    expect(parsed.title).toBe(note.title);
  });

  it('escapes metadata so it cannot break out of the document head', () => {
    const hostile = serializeNote({ ...note, uid: '"><script>x</script>', tags: ['"><b>'] });
    expect(hostile).not.toContain('<script>');
    expect(parseNote(hostile, 'f', 't').uid).toBe('"><script>x</script>');
  });

  it('reads a note written by another program as plain content', () => {
    const parsed = parseNote('<div>Kupić chleb</div>', 'e7', 'Zakupy');
    expect(parsed).toEqual({
      uid: 'e7',
      title: 'Zakupy',
      html: '<div>Kupić chleb</div>',
      tags: [],
      links: [],
    });
  });

  it('ignores malformed link metadata', () => {
    const broken = (value: string) =>
      `<html><head><meta name="nexus-note-links" content="${value}"></head><body>x</body></html>`;
    expect(parseNote(broken('not json'), 'f', 't').links).toEqual([]);
    expect(parseNote(broken('{&quot;a&quot;:1}'), 'f', 't').links).toEqual([]);
    expect(
      parseNote(
        broken(
          '[{&quot;type&quot;:&quot;file&quot;,&quot;ref&quot;:&quot;x&quot;,&quot;title&quot;:&quot;y&quot;},1]',
        ),
        'f',
        't',
      ).links,
    ).toEqual([]);
  });
});

describe('tags as keywords', () => {
  it('turns Polish names into lower-case ASCII slugs', () => {
    expect(tagSlug('Łódź – Ogród!')).toBe('lodz-ogrod');
    expect(tagSlug('  ')).toBe('');
    expect(tagKeyword('Dom')).toBe('$tag-dom');
    expect(tagKeyword('***')).toBeNull();
    expect(tagFromKeyword('$tag-dom')).toBe('dom');
    expect(tagFromKeyword('$seen')).toBeNull();
  });

  it('lists the keywords of a note', () => {
    expect(noteKeywords(['Dom', '***'], true)).toEqual({ $seen: true, $pinned: true, '$tag-dom': true });
    expect(noteKeywords([], false)).toEqual({ $seen: true });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
