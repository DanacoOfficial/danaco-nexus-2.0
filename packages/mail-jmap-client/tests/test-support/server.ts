// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/tests/test-support/server.ts
// Responsibility:   Implements server.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
import { JmapClient } from '../../src/client.ts';
import { CAPABILITIES, type Session } from '../../src/types.ts';

export function session(extra: Record<string, unknown> = {}, maxSizeUpload = 50_000_000): Session {
  return {
    capabilities: {
      [CAPABILITIES.core]: {
        maxSizeUpload,
        maxConcurrentUpload: 4,
        maxSizeRequest: 10_000_000,
        maxConcurrentRequests: 4,
        maxCallsInRequest: 16,
        maxObjectsInGet: 500,
        maxObjectsInSet: 500,
        collationAlgorithms: [],
      },
      ...extra,
    },
    accounts: {
      a1: { name: 'jan@example.com', isPersonal: true, isReadOnly: false, accountCapabilities: {} },
    },
    primaryAccounts: { [CAPABILITIES.mail]: 'a1', [CAPABILITIES.submission]: 'a1' },
    username: 'jan@example.com',
    apiUrl: 'https://mail.example.com/jmap/',
    downloadUrl: 'https://mail.example.com/jmap/download/{accountId}/{blobId}/{name}?accept={type}',
    uploadUrl: 'https://mail.example.com/jmap/upload/{accountId}/',
    eventSourceUrl: 'https://mail.example.com/jmap/eventsource/',
    state: 's1',
  };
}

export type Methods = Record<string, (args: Record<string, unknown>) => Record<string, unknown>>;

export interface RecordedCall {
  name: string;
  args: Record<string, unknown>;
  using: string[];
}

export interface ScriptedServer {
  client: JmapClient;
  calls: RecordedCall[];
  /** Bodies posted to the upload URL, in order. */
  uploads: Blob[];
}

/**
 * A JMAP server that answers the session, the upload URL and each method from `methods`; a method
 * without a handler answers `unknownMethod`. `upload` can fail a given upload by returning a status.
 */
export function scriptedServer(
  methods: Methods,
  options: {
    session?: Session;
    upload?: (index: number) => Response | null;
  } = {},
): ScriptedServer {
  const calls: RecordedCall[] = [];
  const uploads: Blob[] = [];
  const fetchImpl = (input: RequestInfo | URL, init: RequestInit = {}): Promise<Response> => {
    const url = input instanceof Request ? input.url : String(input);
    if (url.endsWith('/.well-known/jmap'))
      return Promise.resolve(Response.json(options.session ?? session()));
    if (url.includes('/jmap/upload/')) {
      const failed = options.upload?.(uploads.length) ?? null;
      uploads.push(init.body as Blob);
      if (failed) return Promise.resolve(failed);
      return Promise.resolve(
        Response.json({
          blobId: `blob-${String(uploads.length)}`,
          type: 'application/octet-stream',
          // A file read in the browser goes as a Blob; the phone app sends bytes from memory.
          size: init.body instanceof Uint8Array ? init.body.byteLength : (init.body as Blob).size,
        }),
      );
    }
    const body = JSON.parse(init.body as string) as {
      using: string[];
      methodCalls: [string, Record<string, unknown>, string][];
    };
    const methodResponses = body.methodCalls.map(([name, args, id]) => {
      calls.push({ name, args, using: body.using });
      const handler = methods[name];
      return handler ? [name, handler(args), id] : ['error', { type: 'unknownMethod' }, id];
    });
    return Promise.resolve(Response.json({ methodResponses, sessionState: 's1' }));
  };
  const client = new JmapClient({
    sessionUrl: 'https://mail.example.com/.well-known/jmap',
    fetch: fetchImpl,
    authorization: () => Promise.resolve('Bearer t'),
  });
  return { client, calls, uploads };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
