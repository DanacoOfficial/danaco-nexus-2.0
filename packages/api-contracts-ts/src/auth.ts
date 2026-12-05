// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/auth.ts
// Responsibility:   Implements auth.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { ProblemError } from "./problems.js";
import { bearerToken, type TokenVerifier } from "./tokens.js";

export const NATIVE_CLIENT_IDS: ReadonlySet<string> = new Set([
  "nexus-home-android",
  "nexus-home-ios",
  "nexus-home-desktop",
]);
export const CSRF_HEADER = "X-Nexus-Request";
export const CSRF_VALUE = "1";
const SAFE_METHODS: ReadonlySet<string> = new Set(["GET", "HEAD", "OPTIONS"]);

export type HeaderSource = Headers | Record<string, string | string[] | undefined>;

/** Minimum potrzebne do uwierzytelnienia; spełniają je adaptery Express, Fastify i NestJS. */
export interface RequestView {
  method: string;
  headers: HeaderSource;
  cookies: Readonly<Record<string, string | undefined>>;
}

export interface Principal {
  sub: string;
  scopes: ReadonlySet<string>;
  clientId: string | null;
  mode: "cookie" | "token";
}

export interface AuthConfig {
  appId: string;
  verifier: TokenVerifier;
  resolveSession: (cookieValue: string) => Promise<Principal | null>;
  allowedOrigins: ReadonlySet<string>;
}

export const sessionCookieName = (appId: string): string => `__Host-nexus_${appId}_session`;

function headerValue(headers: HeaderSource, name: string): string | undefined {
  if (headers instanceof Headers) return headers.get(name) ?? undefined;
  const wanted = name.toLowerCase();
  const key = Object.keys(headers).find((candidate) => candidate.toLowerCase() === wanted);
  const value = key === undefined ? undefined : headers[key];
  return Array.isArray(value) ? value[0] : value;
}

const tokenInvalid = (detail: string): ProblemError =>
  new ProblemError("authentication-required", detail, { reason: "token_invalid" });

function nativeClient(raw: Record<string, unknown>, clientId: string | null): string {
  const authorizedParty = typeof raw["azp"] === "string" ? raw["azp"] : null;
  if (authorizedParty !== null && clientId !== null && clientId !== authorizedParty) {
    throw tokenInvalid("Token niesie sprzeczne oświadczenia klienta.");
  }
  const client = authorizedParty ?? clientId;
  if (client === null || !NATIVE_CLIENT_IDS.has(client)) {
    throw tokenInvalid("Ten token nie może być użyty jako Bearer w tej aplikacji.");
  }
  return client;
}

async function authenticateToken(request: RequestView, config: AuthConfig): Promise<Principal> {
  const claims = await config.verifier.verify(bearerToken(headerValue(request.headers, "Authorization")));
  return {
    sub: claims.sub,
    scopes: claims.scopes,
    clientId: nativeClient(claims.raw, claims.clientId),
    mode: "token",
  };
}

function checkCsrf(request: RequestView, config: AuthConfig): void {
  if (SAFE_METHODS.has(request.method.toUpperCase())) return;
  const marked = headerValue(request.headers, CSRF_HEADER) === CSRF_VALUE;
  const origin = headerValue(request.headers, "Origin");
  if (!marked || origin === undefined || !config.allowedOrigins.has(origin)) {
    throw new ProblemError("forbidden", "Żądanie nie przeszło kontroli pochodzenia.", { reason: "csrf" });
  }
}

async function authenticateCookie(request: RequestView, config: AuthConfig): Promise<Principal> {
  const value = request.cookies[sessionCookieName(config.appId)];
  const principal = value ? await config.resolveSession(value) : null;
  if (principal === null) {
    throw new ProblemError("authentication-required", "Zaloguj się, aby kontynuować.", { reason: "session_missing" });
  }
  checkCsrf(request, config);
  return principal;
}

/** `Authorization` wybiera tryb tokenowy bez powrotu do ciasteczka; CSRF dotyczy tylko ciasteczka. */
export function authenticate(request: RequestView, config: AuthConfig): Promise<Principal> {
  return headerValue(request.headers, "Authorization") === undefined
    ? authenticateCookie(request, config)
    : authenticateToken(request, config);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
