// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/testing/network-recorder.ts
// Responsibility:   Implements network-recorder.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export interface RecordedRequest {
  url: URL;
  method: string;
  headers: Record<string, string>;
  credentials: string | undefined;
  json: unknown;
}

export type FunnelFailure = "none" | "server-error" | "network-error";

const ACTION_RESPONSE = {
  run_id: "run-1",
  status: "accepted",
  status_url: "/api/agent/v1/runs/run-1",
  events_url: "/api/agent/v1/runs/run-1/events",
  presentation: "panel",
};

function headersOf(input: RequestInfo | URL, init: RequestInit | undefined): Record<string, string> {
  const merged = new Headers(input instanceof Request ? input.headers : undefined);
  new Headers(init?.headers).forEach((value, name) => merged.set(name, value));
  const result: Record<string, string> = {};
  merged.forEach((value, name) => {
    result[name.toLowerCase()] = value;
  });
  return result;
}

async function bodyJson(input: RequestInfo | URL, init: RequestInit | undefined): Promise<unknown> {
  const text = typeof init?.body === "string" ? init.body : input instanceof Request ? await input.clone().text() : "";
  if (!text) return undefined;
  try {
    return JSON.parse(text);
  } catch {
    return text;
  }
}

/** Zastępuje `fetch` strony: zapisuje każde żądanie i odpowiada jak BFF aplikacji i BFF usługi Premium. */
export class NetworkRecorder {
  readonly requests: RecordedRequest[] = [];
  funnelFailure: FunnelFailure = "none";

  readonly fetch: typeof fetch = async (input, init) => {
    const raw = input instanceof Request ? input.url : String(input);
    const url = new URL(raw, "https://invalid.example/");
    const record: RecordedRequest = {
      url,
      method: (init?.method ?? (input instanceof Request ? input.method : "GET")).toUpperCase(),
      headers: headersOf(input, init),
      credentials: init?.credentials ?? (input instanceof Request ? input.credentials : undefined),
      json: await bodyJson(input, init),
    };
    this.requests.push(record);
    return this.answer(record);
  };

  private answer(record: RecordedRequest): Response {
    if (record.url.pathname.endsWith("/premium-extension-events")) {
      if (this.funnelFailure === "network-error") throw new TypeError("Błąd sieci");
      return new Response(null, { status: this.funnelFailure === "server-error" ? 500 : 204 });
    }
    if (record.method === "POST" && record.url.pathname.endsWith("/actions")) {
      return Response.json(ACTION_RESPONSE, { status: 202 });
    }
    return new Response(null, { status: 404 });
  }

  to(origin: string): RecordedRequest[] {
    return this.requests.filter((request) => request.url.origin === origin);
  }

  outside(origin: string): RecordedRequest[] {
    return this.requests.filter((request) => request.url.origin !== origin);
  }

  funnel(kind?: string): RecordedRequest[] {
    return this.requests.filter(
      (request) =>
        request.url.pathname.endsWith("/premium-extension-events") &&
        (kind === undefined || (request.json as { kind?: string } | undefined)?.kind === kind),
    );
  }

  clear(): void {
    this.requests.length = 0;
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
