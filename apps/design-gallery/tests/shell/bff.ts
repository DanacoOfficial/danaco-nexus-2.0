// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/shell/bff.ts
// Responsibility:   Implements bff.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Page, Request, Route } from "@playwright/test";
import { assertValidContext } from "./contracts.ts";
import type { Json } from "./contexts.ts";

export interface LoggedRequest {
  method: string;
  url: string;
  headers: Record<string, string>;
  body: string | null;
  resourceType: string;
}

export interface BffOptions {
  app: string;
  /** Odpowiedź kontekstu; funkcja pozwala zmieniać ją między żądaniami. */
  context?: Json | ((count: number) => Json);
  /** Pole zawiera status różny od 200 (na przykład 401, 500) zwracany zamiast kontekstu. */
  contextStatus?: number;
  /** Czeka na rozwiązanie, zanim odpowie na kontekst (stan `loading`). */
  hold?: Promise<void>;
  /** Przerywa połączenie zamiast odpowiadać (brak sieci). */
  abortContext?: boolean;
  /** Pole włącza odpowiedź kontekstu bez walidacji schematem (test odporności na zły wpis). */
  skipValidation?: boolean;
  preferencesStatuses?: number[];
  logoutBody?: Json;
  demo?: { premium?: { status: number; body: Json }; limit?: { status: number; body: Json } };
}

export interface Bff {
  requests: LoggedRequest[];
  options: BffOptions;
  count: (predicate: (request: LoggedRequest) => boolean) => number;
}

const PREMIUM_ORIGIN = "https://agent.danaco-nexus.pl";
export const PAGE_ORIGIN = "http://localhost:4173";
const CORS = {
  "access-control-allow-origin": PAGE_ORIGIN,
  "access-control-allow-credentials": "true",
  "access-control-allow-headers": "content-type,idempotency-key,x-nexus-request",
  "access-control-allow-methods": "POST, GET, OPTIONS",
};
const AVATAR =
  '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" viewBox="0 0 64 64"><rect width="64" height="64" fill="#7B5CFF"/><circle cx="32" cy="24" r="12" fill="#fff"/><path d="M10 64c2-18 14-24 22-24s20 6 22 24z" fill="#fff"/></svg>';
const EVENT_STREAM =
  'event: delta\ndata: {"text":"Streszczenie wiadomości."}\n\nevent: done\ndata: {}\n\n';

function log(request: Request): LoggedRequest {
  return {
    method: request.method(),
    url: request.url(),
    headers: request.headers(),
    body: request.postData(),
    resourceType: request.resourceType(),
  };
}

function json(
  route: Route,
  status: number,
  body: unknown,
  type = "application/json",
): Promise<void> {
  return route.fulfill({ status, contentType: type, body: JSON.stringify(body) });
}

interface ApiState {
  contexts: number;
  patches: number;
}

async function handleContext(route: Route, options: BffOptions, state: ApiState): Promise<void> {
  state.contexts += 1;
  if (options.hold !== undefined && state.contexts === 1) await options.hold;
  if (options.abortContext === true) return route.abort("internetdisconnected");
  if (options.contextStatus !== undefined)
    return json(route, options.contextStatus, { type: "about:blank" });
  const raw =
    typeof options.context === "function" ? options.context(state.contexts) : options.context;
  return json(route, 200, options.skipValidation === true ? raw : assertValidContext(raw));
}

function handlePreferences(route: Route, options: BffOptions, state: ApiState): Promise<void> {
  const status = options.preferencesStatuses?.[state.patches] ?? 200;
  state.patches += 1;
  if (status !== 200) return json(route, status, { type: "precondition-failed", status });
  const theme = (JSON.parse(route.request().postData() ?? "{}") as Json)["theme"];
  return json(route, 200, { version: 100 + state.patches, theme, reduced_motion: false });
}

function handleDemo(route: Route, options: BffOptions, pathname: string): Promise<void> {
  const demo = pathname.match(/\/v1\/demo\/(premium|limit)$/u)?.[1] as
    "premium" | "limit" | undefined;
  const problem = demo === undefined ? undefined : options.demo?.[demo];
  if (problem !== undefined)
    return json(route, problem.status, problem.body, "application/problem+json");
  return route.fulfill({ status: 404, body: "" });
}

async function handleApi(route: Route, bff: Bff, state: ApiState): Promise<void> {
  const { pathname } = new URL(route.request().url());
  const method = route.request().method();
  const { options } = bff;
  const base = `/api/${options.app}/v1`;
  if (pathname === `${base}/shell/context` && method === "GET") {
    return handleContext(route, options, state);
  }
  if (pathname === `${base}/shell/preferences` && method === "PATCH") {
    return handlePreferences(route, options, state);
  }
  if (pathname === `${base}/auth/logout` && method === "POST") {
    const fallback = { logout_url: "https://id.danaco-nexus.pl/wylogowano" };
    return json(route, 200, options.logoutBody ?? fallback);
  }
  if (pathname === `${base}/shell/avatar`) {
    return route.fulfill({ status: 200, contentType: "image/svg+xml", body: AVATAR });
  }
  if (pathname.startsWith(`${base}/premium-extension-events`))
    return route.fulfill({ status: 204 });
  return handleDemo(route, options, pathname);
}

async function handlePremium(route: Route): Promise<void> {
  const request = route.request();
  if (request.method() === "OPTIONS") return route.fulfill({ status: 204, headers: CORS });
  if (request.url().endsWith("/events")) {
    return route.fulfill({
      status: 200,
      headers: { ...CORS, "content-type": "text/event-stream" },
      body: EVENT_STREAM,
    });
  }
  return route.fulfill({
    status: 202,
    headers: CORS,
    contentType: "application/json",
    body: JSON.stringify({
      run_id: "r1",
      events_url: "/api/agent/v1/runs/r1/events",
      presentation: "panel",
    }),
  });
}

/** Funkcja instaluje atrapę BFF aplikacji i usług: odpowiedzi kontekstu walidowane są schematem `ShellContext` z
kontraktów. */
export async function installBff(page: Page, options: BffOptions): Promise<Bff> {
  const requests: LoggedRequest[] = [];
  const bff: Bff = { requests, options, count: (predicate) => requests.filter(predicate).length };
  const state = { contexts: 0, patches: 0 };
  page.on("request", (request) => {
    requests.push(log(request));
  });
  await page.route("**/api/**", (route) => {
    const origin = new URL(route.request().url()).origin;
    return origin === PAGE_ORIGIN ? handleApi(route, bff, state) : route.fallback();
  });
  await page.route(`${PREMIUM_ORIGIN}/**`, handlePremium);
  await page.route(/^https:\/\/[a-z]+\.danaco-nexus\.pl\/(?!api\/).*/u, (route) =>
    route.fulfill({
      status: 200,
      contentType: "text/html",
      body: "<!doctype html><title>Nexus</title>",
    }),
  );
  return bff;
}

export const premiumOrigin = PREMIUM_ORIGIN;

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
