// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/src/testing/fake-billing.ts
// Responsibility:   Implements fake-billing.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  FAKE_CATALOG,
  FAKE_COUPON,
  FAKE_CREDITS,
  FAKE_INVOICE,
  FAKE_LEDGER,
  FAKE_PAYMENT_METHODS,
  FAKE_SUBSCRIPTION,
  FAKE_TRANSACTION,
  FAKE_WALLET_SUMMARY,
} from "./fake-data.ts";
import { problemResult, readClaims, toResponse } from "./fake-http.ts";
import type { FakeResult } from "./fake-http.ts";

const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const API = "/api/billing/v1";
const TIERS = ["free", "standard", "premium", "professional", "business", "ultra"];
const PERIODS = ["month", "year"];

export interface RecordedCall {
  method: string;
  path: string;
  query: Record<string, string>;
  headers: Record<string, string>;
  body: unknown;
  status: number;
}

export interface FakeBilling {
  fetch: typeof fetch;
  calls: RecordedCall[];
  reset: () => void;
}

interface RouteRequest {
  params: Record<string, string>;
  body: Record<string, unknown>;
}

interface Route {
  method: "GET" | "POST";
  pattern: RegExp;
  public?: boolean;
  handle: (request: RouteRequest) => FakeResult;
}

const invalid = (pointer: string, detail: string): FakeResult =>
  problemResult(422, "validation-failed", "Niepoprawne dane", {
    errors: [{ pointer, detail, code: "invalid" }],
  });

function checkChoice(body: Record<string, unknown>, field: string, allowed: string[]) {
  return allowed.includes(String(body[field]))
    ? null
    : invalid(`/${field}`, "Niedozwolona wartość");
}

function checkoutResult({ body }: RouteRequest): FakeResult {
  const failure =
    checkChoice(body, "tier", TIERS) ??
    checkChoice(body, "period", PERIODS) ??
    (body["accept_terms"] === true
      ? null
      : invalid("/accept_terms", "Wymagana zgoda na regulamin")) ??
    (typeof body["immediate_performance"] === "boolean"
      ? null
      : invalid("/immediate_performance", "Wymagane oświadczenie"));
  return (
    failure ?? { status: 200, body: { url: "https://checkout.example/session", mode: "checkout" } }
  );
}

function planChangeResult({ body }: RouteRequest): FakeResult {
  const failure = checkChoice(body, "tier", TIERS) ?? checkChoice(body, "period", PERIODS);
  if (failure) return failure;
  if (body["token"] === "stale")
    return problemResult(409, "conflict", "Konflikt stanu", { conflict: "state" });
  return { status: 200, body: { ...FAKE_SUBSCRIPTION, tier: body["tier"] } };
}

const ok = (body: unknown): FakeResult => ({ status: 200, body });
const url = (value: string): FakeResult => ok({ url: value });
const page = (body: object): FakeResult => ok(body);

const ROUTES: Route[] = [
  { method: "GET", pattern: /^\/catalog$/, public: true, handle: () => ok(FAKE_CATALOG) },
  { method: "GET", pattern: /^\/subscription$/, handle: () => ok(FAKE_SUBSCRIPTION) },
  { method: "POST", pattern: /^\/checkout-sessions$/, handle: checkoutResult },
  {
    method: "POST",
    pattern: /^\/checkout-sessions\/(?<session_id>[^/]+)\/sync$/,
    handle: () => ok({ synced: true, subscription: FAKE_SUBSCRIPTION }),
  },
  {
    method: "POST",
    pattern: /^\/plan-changes\/preview$/,
    handle: ({ body }) =>
      checkChoice(body, "tier", TIERS) ??
      checkChoice(body, "period", PERIODS) ??
      ok({
        net_minor: 1000,
        gross_minor: 1230,
        currency: "pln",
        token: "preview-token",
        expires_in: 3600,
      }),
  },
  { method: "POST", pattern: /^\/plan-changes$/, handle: planChangeResult },
  {
    method: "POST",
    pattern: /^\/portal-sessions$/,
    handle: () => url("https://portal.example/session"),
  },
  {
    method: "POST",
    pattern: /^\/coupons\/validate$/,
    handle: ({ body }) =>
      body["code"] === FAKE_COUPON.code ? ok(FAKE_COUPON) : invalid("/code", "Nieznany kupon"),
  },
  {
    method: "GET",
    pattern: /^\/invoices$/,
    handle: () => page({ items: [FAKE_INVOICE], next_cursor: null }),
  },
  {
    method: "GET",
    pattern: /^\/invoices\/(?<invoice_id>[^/]+)$/,
    handle: ({ params }) =>
      params["invoice_id"] === FAKE_INVOICE.id
        ? ok(FAKE_INVOICE)
        : problemResult(404, "not-found", "Nie znaleziono"),
  },
  {
    method: "GET",
    pattern: /^\/transactions$/,
    handle: () => page({ items: [FAKE_TRANSACTION], next_cursor: null }),
  },
  { method: "GET", pattern: /^\/credits$/, handle: () => ok(FAKE_CREDITS) },
  { method: "GET", pattern: /^\/credits\/ledger$/, handle: () => page(FAKE_LEDGER) },
  {
    method: "POST",
    pattern: /^\/top-ups$/,
    handle: ({ body }) =>
      FAKE_CATALOG.top_up_amounts_minor.includes(Number(body["amount_minor"]))
        ? url("https://checkout.example/top-up")
        : invalid("/amount_minor", "Niedozwolona kwota"),
  },
  { method: "GET", pattern: /^\/payment-methods$/, handle: () => ok(FAKE_PAYMENT_METHODS) },
  { method: "GET", pattern: /^\/wallet\/summary$/, handle: () => ok(FAKE_WALLET_SUMMARY) },
  { method: "POST", pattern: /^\/funnel\/source$/, handle: () => ({ status: 204 }) },
];

function authorize(route: Route, headers: Headers, audience: string): FakeResult | null {
  if (route.public) return null;
  const claims = readClaims(headers.get("authorization"));
  if (!claims)
    return problemResult(401, "authentication-required", "Wymagane zalogowanie", {
      reason: "token_invalid",
    });
  const scopes = claims.scope.split(" ");
  const needed =
    route.method === "GET"
      ? ["nexus.billing", "nexus.billing.read"]
      : ["nexus.billing", "nexus.billing.write"];
  if (claims.aud !== audience || !needed.some((scope) => scopes.includes(scope))) {
    return problemResult(403, "forbidden", "Brak uprawnienia do tej operacji", {
      reason: "scope",
    });
  }
  return null;
}

type Replays = Map<string, { fingerprint: string; result: FakeResult }>;

function handleWithReplay(
  replays: Replays,
  route: Route,
  path: string,
  headers: Headers,
  body: Record<string, unknown>,
): FakeResult {
  const params = route.pattern.exec(path.slice(API.length))?.groups ?? {};
  if (route.method === "GET") return route.handle({ params, body });
  const key = headers.get("idempotency-key");
  if (!key || !UUID_PATTERN.test(key)) {
    return problemResult(400, "bad-request", "Nieprawidłowe żądanie", {
      detail: "Brak Idempotency-Key",
    });
  }
  const slot = `${headers.get("authorization")}|${path}|${key}`;
  const fingerprint = JSON.stringify(body);
  const earlier = replays.get(slot);
  if (earlier) {
    return earlier.fingerprint === fingerprint
      ? earlier.result
      : problemResult(422, "idempotency-key-reused", "Ten klucz idempotencji użyto z inną treścią");
  }
  const result = route.handle({ params, body });
  replays.set(slot, { fingerprint, result });
  return result;
}

function findRoute(method: string, path: string): Route | undefined {
  if (!path.startsWith(API)) return undefined;
  return ROUTES.find((r) => r.method === method && r.pattern.test(path.slice(API.length)));
}

function parseBody(init: RequestInit | undefined): Record<string, unknown> {
  return typeof init?.body === "string" ? (JSON.parse(init.body) as Record<string, unknown>) : {};
}

function urlOf(input: string | URL | Request): string | URL {
  return typeof input === "string" || input instanceof URL ? input : input.url;
}

function hasBody(init: RequestInit | undefined): boolean {
  return init?.body !== undefined;
}

function recordCall(
  request: { method: string; target: URL; headers: Headers; body: Record<string, unknown> | undefined },
  result: FakeResult,
): RecordedCall {
  return {
    method: request.method,
    path: request.target.pathname,
    query: Object.fromEntries(request.target.searchParams),
    headers: Object.fromEntries(request.headers),
    body: request.body,
    status: result.status,
  };
}

export function createFakeBilling(options: { audience?: string } = {}): FakeBilling {
  const audience = options.audience ?? "nexus-billing";
  const calls: RecordedCall[] = [];
  const replays: Replays = new Map();

  const fakeFetch = async (input: string | URL | Request, init?: RequestInit) => {
    init?.signal?.throwIfAborted();
    const target = new URL(urlOf(input));
    const headers = new Headers(init?.headers);
    const method = (init?.method ?? "GET").toUpperCase();
    const path = target.pathname;
    const route = findRoute(method, path);
    const body = parseBody(init);
    const result = route
      ? (authorize(route, headers, audience) ?? handleWithReplay(replays, route, path, headers, body))
      : problemResult(404, "not-found", "Nie znaleziono");
    calls.push(recordCall({ method, target, headers, body: hasBody(init) ? body : undefined }, result));
    return toResponse(result, headers.get("x-request-id") ?? "fake-request");
  };

  return {
    fetch: fakeFetch as typeof fetch,
    calls,
    reset: () => ((calls.length = 0), replays.clear()),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
