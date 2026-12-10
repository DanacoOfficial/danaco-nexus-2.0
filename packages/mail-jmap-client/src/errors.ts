// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/mail-jmap-client/src/errors.ts
// Responsibility:   Implements errors.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-10
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Request-level failure (RFC 8620 §3.6.1): the whole request was rejected, no method ran. */
export class JmapRequestError extends Error {
  constructor(
    readonly status: number,
    readonly type: string,
    readonly detail: string | null = null,
  ) {
    super(detail ? `${type}: ${detail}` : type);
    this.name = 'JmapRequestError';
  }

  /** The access token expired or was revoked; a fresh token may succeed. */
  get isUnauthorized(): boolean {
    return this.status === 401;
  }
}

/** Method-level error (RFC 8620 §3.6.2) of one call inside a request. */
export class JmapMethodError extends Error {
  constructor(
    readonly method: string,
    readonly type: string,
    readonly description: string | null = null,
  ) {
    super(`${method} failed: ${type}${description ? ` (${description})` : ''}`);
    this.name = 'JmapMethodError';
  }

  /** `cannotCalculateChanges`: the client must discard its cache of the type and fetch again. */
  get requiresResync(): boolean {
    return this.type === 'cannotCalculateChanges';
  }
}

/** Network failure or timeout before a response arrived; the request may or may not have run. */
export class JmapNetworkError extends Error {
  constructor(override readonly cause: unknown) {
    super(`JMAP server unreachable: ${cause instanceof Error ? cause.message : String(cause)}`);
    this.name = 'JmapNetworkError';
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
