// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/test-support/drafts.ts
// Responsibility:   Implements drafts.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { type DraftInput, draftObject } from '../../src/draft.ts';

/** A draft object for the given overrides, with a sender and one recipient filled in. */
export function buildDraftObject(overrides: Partial<DraftInput>): Record<string, unknown> {
  return draftObject(
    {
      identity: { name: 'Jan', email: 'jan@example.com' },
      to: [{ email: 'anna@example.com' }],
      subject: 'Temat',
      textBody: 'Treść',
      ...overrides,
    },
    'drafts',
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
