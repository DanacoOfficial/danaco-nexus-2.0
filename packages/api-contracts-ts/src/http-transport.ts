// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/http-transport.ts
// Responsibility:   Implements http-transport.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export const TIMEOUT_MS = 5000;
const LOOPBACK_HOSTS = new Set(["127.0.0.1", "localhost", "[::1]"]);

export class InsecureUrlError extends Error {}

/** Dopuszcza wyłącznie `https` albo `http` na pętli zwrotnej. */
export function requireSafeUrl(url: string): void {
  const parsed = new URL(url);
  const secure = parsed.protocol === "https:" && parsed.hostname !== "";
  if (secure || (parsed.protocol === "http:" && LOOPBACK_HOSTS.has(parsed.hostname))) return;
  throw new InsecureUrlError("adres musi używać https albo pętli zwrotnej");
}

export type JsonObject = Record<string, unknown>;

async function readJson(response: Response): Promise<JsonObject> {
  if (!response.ok) throw new Error(`odpowiedź HTTP ${response.status}`);
  return (await response.json()) as JsonObject;
}

export async function getJson(url: string): Promise<JsonObject> {
  requireSafeUrl(url);
  return readJson(await fetch(url, { signal: AbortSignal.timeout(TIMEOUT_MS) }));
}

export async function postForm(url: string, form: Record<string, string>): Promise<JsonObject> {
  requireSafeUrl(url);
  return readJson(
    await fetch(url, {
      method: "POST",
      body: new URLSearchParams(form),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    }),
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
