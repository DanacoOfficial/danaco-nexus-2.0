// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/test/auth.test.ts
// Responsibility:   Implements auth.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { exportJWK, generateKeyPair, SignJWT, type CryptoKey, type JWK } from "jose";
import { beforeAll, describe, expect, it } from "vitest";
import {
  authenticate,
  JwksCache,
  ProblemError,
  sessionCookieName,
  TokenVerifier,
  type AuthConfig,
  type Principal,
  type RequestView,
} from "../src/index.js";

const ISSUER = "https://identity.example";
const APP_ID = "mail";
const ORIGIN = "https://mail.danaco-nexus.pl";
const SESSION: Principal = {
  sub: "user-1",
  scopes: new Set(["nexus.mail.read"]),
  clientId: null,
  mode: "cookie",
};

let privateKey: CryptoKey;
let publicJwk: JWK;

beforeAll(async () => {
  const pair = await generateKeyPair("ES256", { extractable: true });
  privateKey = pair.privateKey;
  publicJwk = { ...(await exportJWK(pair.publicKey)), kid: "k1", alg: "ES256", use: "sig" };
});

async function makeToken(claims: Record<string, unknown> = {}, audience = `nexus-${APP_ID}`) {
  const now = Math.floor(Date.now() / 1000);
  const payload = { scope: "nexus.mail.read", client_id: "nexus-home-android", ...claims };
  const present = Object.fromEntries(Object.entries(payload).filter(([, value]) => value !== null));
  return new SignJWT(present)
    .setProtectedHeader({ alg: "ES256", kid: "k1", typ: "at+jwt" })
    .setIssuer(ISSUER)
    .setAudience(audience)
    .setSubject("user-1")
    .setIssuedAt(now)
    .setExpirationTime(now + 300)
    .sign(privateKey);
}

const config = (): AuthConfig => ({
  appId: APP_ID,
  verifier: new TokenVerifier({
    issuer: ISSUER,
    audience: `nexus-${APP_ID}`,
    jwks: new JwksCache("https://identity.example/jwks", async () => ({ keys: [publicJwk] })),
  }),
  resolveSession: async (value) => (value === "valid-session" ? SESSION : null),
  allowedOrigins: new Set([ORIGIN]),
});

const bearer = (token: string) => ({ Authorization: `Bearer ${token}` });
const request = (overrides: Partial<RequestView> = {}): RequestView => ({
  method: "GET",
  headers: {},
  cookies: {},
  ...overrides,
});
const cookieRequest = (method: string, headers: Record<string, string> = {}): RequestView =>
  request({ method, headers, cookies: { [sessionCookieName(APP_ID)]: "valid-session" } });

async function rejection(promise: Promise<unknown>): Promise<ProblemError> {
  const error: unknown = await promise.then(
    () => undefined,
    (reason: unknown) => reason,
  );
  expect(error).toBeInstanceOf(ProblemError);
  return error as ProblemError;
}

describe("authenticate: token natywny", () => {
  it.each(["nexus-home-android", "nexus-home-ios", "nexus-home-desktop"])("przyjmuje klienta %s", async (client) => {
    const token = await makeToken({ client_id: client });
    const principal = await authenticate(request({ headers: bearer(token) }), config());
    expect([principal.sub, principal.clientId, principal.mode]).toEqual(["user-1", client, "token"]);
    expect([...principal.scopes]).toEqual(["nexus.mail.read"]);
  });

  it("o kliencie rozstrzyga oświadczenie azp", async () => {
    const token = await makeToken({ client_id: null, azp: "nexus-home-ios" });
    const principal = await authenticate(request({ headers: bearer(token) }), config());
    expect(principal.clientId).toBe("nexus-home-ios");
  });

  it.each([
    ["klient przeglądarkowy", { client_id: "nexus-mail-web" }],
    ["brak klienta", { client_id: null }],
    ["azp spoza listy", { client_id: null, azp: "nexus-mail-web" }],
    ["sprzeczne client_id i azp", { client_id: "nexus-home-android", azp: "nexus-mail-web" }],
  ])("odrzuca 401: %s", async (_name, claims) => {
    const error = await rejection(authenticate(request({ headers: bearer(await makeToken(claims)) }), config()));
    expect([error.status, error.code, error.extensions["reason"]]).toEqual([401, "authentication-required", "token_invalid"]);
  });

  it("odrzuca token z cudzym odbiorcą", async () => {
    const token = await makeToken({}, "nexus-cloud");
    expect((await rejection(authenticate(request({ headers: bearer(token) }), config()))).status).toBe(401);
  });

  it("nagłówek Bearer nigdy nie wraca do ciasteczka", async () => {
    const view = { ...cookieRequest("GET"), headers: { authorization: "Bearer nie-token" } };
    expect((await rejection(authenticate(view, config()))).status).toBe(401);
  });

  it("zapis z tokenem pomija kontrolę CSRF", async () => {
    const token = await makeToken();
    const principal = await authenticate(request({ method: "POST", headers: bearer(token) }), config());
    expect(principal.mode).toBe("token");
  });

  it("czyta nagłówek z obiektu Headers", async () => {
    const headers = new Headers(bearer(await makeToken()));
    expect((await authenticate(request({ headers }), config())).mode).toBe("token");
  });
});

describe("authenticate: ciasteczko", () => {
  it("odczyt nie wymaga nagłówka CSRF", async () => {
    expect(await authenticate(cookieRequest("GET"), config())).toBe(SESSION);
  });

  it("zapis z nagłówkiem i pochodzeniem przechodzi", async () => {
    const view = cookieRequest("POST", { "X-Nexus-Request": "1", Origin: ORIGIN });
    expect(await authenticate(view, config())).toBe(SESSION);
  });

  it.each([
    ["bez nagłówków", {}],
    ["bez X-Nexus-Request", { Origin: ORIGIN }],
    ["bez Origin", { "X-Nexus-Request": "1" }],
    ["obce pochodzenie", { "X-Nexus-Request": "1", Origin: "https://obcy.example" }],
    ["zła wartość znacznika", { "X-Nexus-Request": "0", Origin: ORIGIN }],
  ])("zapis %s kończy się 403 csrf", async (_name, headers) => {
    const error = await rejection(authenticate(cookieRequest("DELETE", headers), config()));
    expect([error.status, error.extensions["reason"]]).toEqual([403, "csrf"]);
  });

  it.each([{}, { [sessionCookieName(APP_ID)]: "nieznana" }])("brak albo nieznana sesja to 401: %j", async (cookies) => {
    const error = await rejection(authenticate(request({ cookies }), config()));
    expect([error.status, error.extensions["reason"]]).toEqual([401, "session_missing"]);
  });

  it("nazwa ciasteczka ma przedrostek __Host-", () => {
    expect(sessionCookieName("mail")).toBe("__Host-nexus_mail_session");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
