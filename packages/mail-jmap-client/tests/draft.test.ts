// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/draft.test.ts
// Responsibility:   Implements draft.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from 'vitest';
import { bodyStructure, type DraftInput, draftObject } from '../src/draft.ts';

const base: DraftInput = {
  identity: { name: 'Jan', email: 'jan@example.com' },
  to: [{ name: 'Anna', email: 'anna@example.com' }],
  subject: 'Plan',
  textBody: 'Treść',
};

describe('draft object', () => {
  it('describes a text message with the shortcut properties', () => {
    const draft = draftObject(base, 'drafts');
    expect(draft).toMatchObject({
      mailboxIds: { drafts: true },
      keywords: { $draft: true, $seen: true },
      from: [{ name: 'Jan', email: 'jan@example.com' }],
      textBody: [{ partId: 'text', type: 'text/plain' }],
      attachments: [],
    });
    expect(draft).not.toHaveProperty('htmlBody');
    expect(draft).not.toHaveProperty('bodyStructure');
    expect(draft).not.toHaveProperty('replyTo');
  });

  it('adds reply-to, importance and the read receipt request as properties and headers', () => {
    const draft = draftObject(
      {
        ...base,
        replyTo: [{ email: 'biuro@example.com' }],
        importance: 'high',
        readReceipt: true,
        inReplyTo: ['<m@x>'],
        references: ['<m@x>'],
      },
      'drafts',
    );
    expect(draft).toMatchObject({
      replyTo: [{ name: null, email: 'biuro@example.com' }],
      'header:Importance:asText': 'high',
      'header:X-Priority:asText': '1',
      'header:Disposition-Notification-To:asText': 'jan@example.com',
      inReplyTo: ['<m@x>'],
      references: ['<m@x>'],
    });
    expect(draftObject({ ...base, importance: 'low' }, 'drafts')).toMatchObject({
      'header:X-Priority:asText': '5',
    });
    expect(draftObject({ ...base, importance: 'normal' }, 'drafts')).not.toHaveProperty(
      'header:Importance:asText',
    );
  });

  it('keeps attachments as plain attachments while the HTML has no pictures', () => {
    const draft = draftObject(
      {
        ...base,
        htmlBody: '<p>x</p>',
        attachments: [{ blobId: 'b1', type: 'application/pdf', name: 'a.pdf', size: 10 }],
      },
      'drafts',
    );
    expect(draft).toMatchObject({
      htmlBody: [{ partId: 'html', type: 'text/html' }],
      attachments: [{ blobId: 'b1', disposition: 'attachment', size: 10 }],
    });
    expect(draft).not.toHaveProperty('bodyStructure');
  });

  it('builds the MIME tree when the HTML refers to pictures', () => {
    const image = { blobId: 'b2', type: 'image/png', name: 'a.png', size: 3, cid: 'c1@x' };
    const attachment = { blobId: 'b1', type: 'application/pdf', name: 'a.pdf', size: 10 };
    const draft = draftObject(
      { ...base, htmlBody: '<img src="cid:c1@x">', inlineImages: [image], attachments: [attachment] },
      'drafts',
    );
    expect(draft).not.toHaveProperty('textBody');
    expect(draft).not.toHaveProperty('attachments');
    expect(draft['bodyStructure']).toEqual({
      type: 'multipart/mixed',
      subParts: [
        {
          type: 'multipart/alternative',
          subParts: [
            { partId: 'text', type: 'text/plain' },
            {
              type: 'multipart/related',
              subParts: [
                { partId: 'html', type: 'text/html' },
                { blobId: 'b2', type: 'image/png', name: 'a.png', cid: 'c1@x', disposition: 'inline' },
              ],
            },
          ],
        },
        { blobId: 'b1', type: 'application/pdf', name: 'a.pdf', disposition: 'attachment' },
      ],
    });
  });

  it('needs no multipart/mixed without attachments', () => {
    const structure = bodyStructure({
      ...base,
      htmlBody: '<p></p>',
      inlineImages: [{ blobId: 'b2', type: 'image/png', name: 'a.png', size: 3, cid: 'c1@x' }],
    });
    expect(structure['type']).toBe('multipart/alternative');
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
