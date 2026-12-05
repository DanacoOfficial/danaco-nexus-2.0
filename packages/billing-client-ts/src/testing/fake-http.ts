// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/src/testing/fake-http.ts
// Responsibility:   Implements fake-http.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Problem } from "../types.ts";

const PROBLEM_BASE = "https://danaco-nexus.pl/problemy/";

export interface FakeResult {
  status: number;
  body?: unknown;
}

export function problemResult(
  status: number,
  code: string,
  title: string,
  extra: Record<string, unknown> = {},
): FakeResult {
  const body: Problem = { type: `${PROBLEM_BASE}${code}`, title, status, ...extra };
  return { status, body };
}

export function toResponse(result: FakeResult, requestId: string): Response {
  const headers = new Headers({ "X-Request-Id": requestId });
  if (result.body === undefined) return new Response(null, { status: result.status, headers });
  headers.set(
    "Content-Type",
    result.status >= 400 ? "application/problem+json" : "application/json",
  );
  return new Response(JSON.stringify(result.body), { status: result.status, headers });
}

export interface TokenClaims {
  aud: string;
  scope: string;
  sub: string;
}

function encode(value: unknown): string {
  return Buffer.from(JSON.stringify(value)).toString("base64url");
}

export function fakeAccessToken(claims: Partial<TokenClaims> = {}): string {
  const payload: TokenClaims = {
    aud: "nexus-billing",
    scope: "nexus.billing",
    sub: "account-1",
    ...claims,
  };
  return `${encode({ alg: "none", typ: "JWT" })}.${encode(payload)}.fake`;
}

export function readClaims(authorization: string | null): TokenClaims | null {
  const token = authorization?.match(/^Bearer (\S+)$/)?.[1];
  const payload = token?.split(".")[1];
  if (!payload) return null;
  try {
    return JSON.parse(Buffer.from(payload, "base64url").toString("utf8")) as TokenClaims;
  } catch {
    return null;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
