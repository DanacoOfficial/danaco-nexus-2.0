// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/support/samples.ts
// Responsibility:   Implements samples.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { buildEvent, type Envelope } from "../../src/envelope.js";

export const SUBJECT = "6f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b";
export const FILE_DATA = {
  object_id: "48211",
  node_type: "file",
  size_bytes: 48211,
  mime_type: "image/jpeg",
  parent_id: "3310",
  etag: "6512ab",
};
export const FILE_SOURCE = "nexus-cloud/worker";
export const FILE_TYPE = "cloud.file.created";
export const FILE_GROUP = "photos.ingest";
export const DELETION_ID = "3b9d6f0e-1f7c-4c55-a0d2-9c1e7b5a4f21";

export function fileEvent(overrides: { data?: Record<string, unknown>; type?: string; source?: string } = {}): Envelope {
  return buildEvent({
    type: overrides.type ?? FILE_TYPE,
    source: overrides.source ?? FILE_SOURCE,
    subject: SUBJECT,
    data: { ...FILE_DATA, ...overrides.data },
  });
}

export function deletionEvent(deletionId = DELETION_ID, subject = SUBJECT): Envelope {
  return buildEvent({
    type: "identity.account.deleted",
    source: "nexus-identity/worker",
    subject,
    data: {
      deletion_id: deletionId,
      reason: "user",
      requested_at: "2026-10-03T21:15:04Z",
      required_consumers: ["cloud"],
      mailbox_address: null,
      organization_ids: [],
    },
  });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
