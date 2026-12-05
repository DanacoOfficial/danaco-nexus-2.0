// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/src/transport.ts
// Responsibility:   Implements transport.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { BillingApiError, BillingNetworkError } from "./errors.ts";
import type { Problem } from "./types.ts";

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export interface BillingClientOptions {
  baseUrl: string;
  getToken: () => string | Promise<string>;
  fetch?: typeof fetch;
  newRequestId?: () => string;
}

export interface CallOptions {
  requestId?: string;
  idempotencyKey?: string;
  signal?: AbortSignal;
}

export interface RequestSpec {
  method: "GET" | "POST";
  path: string;
  query?: object;
  body?: unknown;
  authenticated?: boolean;
  idempotent?: boolean;
}

export type Transport = <T>(spec: RequestSpec, call?: CallOptions) => Promise<T>;

function buildUrl(baseUrl: string, spec: RequestSpec): string {
  const url = new URL(spec.path, baseUrl.endsWith("/") ? baseUrl : `${baseUrl}/`);
  for (const [name, value] of Object.entries(spec.query ?? {})) {
    if (value !== undefined) url.searchParams.set(name, String(value));
  }
  return url.toString();
}

function resolveIdempotencyKey(call: CallOptions | undefined): string {
  const key = call?.idempotencyKey ?? crypto.randomUUID();
  if (!UUID_PATTERN.test(key)) {
    throw new TypeError("Klucz idempotencji musi być identyfikatorem UUID");
  }
  return key;
}

async function readProblem(response: Response): Promise<Problem | null> {
  const type = response.headers.get("content-type") ?? "";
  if (!type.includes("json")) return null;
  try {
    return (await response.json()) as Problem;
  } catch {
    return null;
  }
}

function buildInit(
  spec: RequestSpec,
  call: CallOptions | undefined,
  requestId: string,
  token: string | undefined,
): RequestInit {
  const headers = new Headers({ Accept: "application/json, application/problem+json" });
  headers.set("X-Request-Id", requestId);
  if (token !== undefined) headers.set("Authorization", `Bearer ${token}`);
  if (spec.idempotent) headers.set("Idempotency-Key", resolveIdempotencyKey(call));
  const init: RequestInit = { method: spec.method, headers };
  if (spec.body !== undefined) {
    headers.set("Content-Type", "application/json");
    init.body = JSON.stringify(spec.body);
  }
  if (call?.signal) init.signal = call.signal;
  return init;
}

export function createTransport(options: BillingClientOptions): Transport {
  const send = options.fetch ?? globalThis.fetch.bind(globalThis);
  const newRequestId = options.newRequestId ?? (() => crypto.randomUUID());

  return async <T>(spec: RequestSpec, call?: CallOptions): Promise<T> => {
    const token = spec.authenticated === false ? undefined : await options.getToken();
    const init = buildInit(spec, call, call?.requestId ?? newRequestId(), token);

    let response: Response;
    try {
      response = await send(buildUrl(options.baseUrl, spec), init);
    } catch (cause) {
      throw new BillingNetworkError("Nie udało się połączyć z nexus-billing", { cause });
    }
    if (!response.ok) {
      throw new BillingApiError(
        response.status,
        await readProblem(response),
        response.headers.get("x-request-id"),
      );
    }
    return (response.status === 204 ? undefined : await response.json()) as T;
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
