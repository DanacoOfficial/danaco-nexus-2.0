// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/test/tokens-and-scopes.test.ts
// Responsibility:   Implements tokens-and-scopes.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { exportJWK, exportPKCS8, generateKeyPair, jwtVerify, SignJWT, type JWK, type CryptoKey } from "jose";
import { beforeAll, describe, expect, it } from "vitest";
import {
  ASSERTION_LIFETIME_SECONDS,
  bearerToken,
  expandScopes,
  JwksCache,
  ProblemError,
  requireScope,
  ServiceTokenClient,
  ServiceTokenError,
  TokenVerifier,
} from "../src/index.js";

const ISSUER = "https://identity.example";
const AUDIENCE = "nexus-cloud";
const ENDPOINT = "https://identity.example/oauth/token";

let privateKey: CryptoKey;
let publicJwk: JWK;

beforeAll(async () => {
  const pair = await generateKeyPair("ES256", { extractable: true });
  privateKey = pair.privateKey;
  publicJwk = { ...(await exportJWK(pair.publicKey)), kid: "k1", alg: "ES256", use: "sig" };
});

async function makeToken(overrides: Record<string, unknown> = {}, header: Record<string, unknown> = {}) {
  const now = Math.floor(Date.now() / 1000);
  const claims = { scope: "nexus.cloud", client_id: "app", ...overrides };
  return new SignJWT(claims)
    .setProtectedHeader({ alg: "ES256", kid: "k1", typ: "at+jwt", ...header })
    .setIssuer((overrides["iss"] as string | undefined) ?? ISSUER)
    .setAudience((overrides["aud"] as string | undefined) ?? AUDIENCE)
    .setSubject("user-1")
    .setIssuedAt((overrides["iat"] as number | undefined) ?? now)
    .setExpirationTime((overrides["exp"] as number | undefined) ?? now + 300)
    .sign(privateKey);
}

const verifier = () =>
  new TokenVerifier({
    issuer: ISSUER,
    audience: AUDIENCE,
    jwks: new JwksCache("https://identity.example/jwks", async () => ({ keys: [publicJwk] })),
  });

describe("TokenVerifier", () => {
  it("poprawny token daje rozwinięte zakresy", async () => {
    const claims = await verifier().verify(await makeToken());
    expect(claims.sub).toBe("user-1");
    expect(claims.scopes.has("nexus.cloud.read") && claims.scopes.has("nexus.cloud.write")).toBe(true);
  });

  it.each([
    { aud: "nexus-mail" },
    { iss: "https://obcy.example" },
    { exp: 1, iat: 0 },
  ])("odrzuca token z %j", async (overrides) => {
    await expect(verifier().verify(await makeToken(overrides))).rejects.toMatchObject({ status: 401 });
  });

  it("odrzuca zły typ, nieznany klucz, obcy podpis i śmieć", async () => {
    await expect(verifier().verify(await makeToken({}, { typ: "JWT" }))).rejects.toBeInstanceOf(ProblemError);
    await expect(verifier().verify(await makeToken({}, { kid: "inny" }))).rejects.toBeInstanceOf(ProblemError);
    const other = await generateKeyPair("ES256");
    const foreign = await new SignJWT({})
      .setProtectedHeader({ alg: "ES256", kid: "k1", typ: "at+jwt" })
      .setIssuer(ISSUER)
      .setAudience(AUDIENCE)
      .setSubject("u")
      .setIssuedAt()
      .setExpirationTime("5m")
      .sign(other.privateKey);
    await expect(verifier().verify(foreign)).rejects.toBeInstanceOf(ProblemError);
    await expect(verifier().verify("to-nie-jest-token")).rejects.toBeInstanceOf(ProblemError);
  });
});

describe("JwksCache", () => {
  it("odświeża po TTL i przy nieznanym kid", async () => {
    let calls = 0;
    let now = 0;
    const cache = new JwksCache("https://x.example/jwks", async () => (calls++, { keys: [publicJwk] }), 10, () => now);
    await cache.keyFor("k1");
    await cache.keyFor("k1");
    expect(calls).toBe(1);
    now = 11;
    await cache.keyFor("k1");
    expect(calls).toBe(2);
    expect(await cache.keyFor("nowy")).toBeUndefined();
    expect(calls).toBe(3);
  });
});

describe("zakresy i nagłówek Bearer", () => {
  it("requireScope odmawia przy braku zakresu", async () => {
    const claims = await verifier().verify(await makeToken({ scope: "nexus.cloud.read" }));
    requireScope(claims, "nexus.cloud.read");
    expect(() => requireScope(claims, "nexus.cloud.write")).toThrowError(ProblemError);
  });

  it.each([null, undefined, "", "Basic abc", "Bearer ", "Bearer    "])("odrzuca nagłówek %j", (header) => {
    expect(() => bearerToken(header)).toThrowError(ProblemError);
  });

  it("wyciąga token", () => {
    expect(bearerToken("Bearer abc.def")).toBe("abc.def");
  });

  it("rozwija zakresy i aliasy przejściowe", () => {
    const expanded = expandScopes(["nexus.mail", "nexus.sync", "openid"]);
    for (const scope of ["nexus.mail.read", "nexus.mail.write", "nexus.one.sync", "openid"]) {
      expect(expanded.has(scope)).toBe(true);
    }
    expect(expanded.has("nexus.cloud.read")).toBe(false);
  });
});

describe("ServiceTokenClient", () => {
  async function client(transport: (url: string, form: Record<string, string>) => Promise<Record<string, unknown>>, clock: () => number) {
    return new ServiceTokenClient({
      clientId: "nexus-mail",
      privateKeyPem: await exportPKCS8(privateKey),
      keyId: "svc-1",
      tokenUrl: ENDPOINT,
      transport,
      clock,
    });
  }

  it("pamięta token na odbiorcę do marginesu przed wygaśnięciem", async () => {
    const sent: Record<string, string>[] = [];
    let now = 1000;
    const service = await client(async (_url, form) => {
      sent.push(form);
      return { access_token: `t${sent.length}`, expires_in: 300 };
    }, () => now);
    expect(await service.tokenFor("billing")).toBe("t1");
    expect(await service.tokenFor("billing")).toBe("t1");
    expect(await service.tokenFor("cloud")).toBe("t2");
    now += 250;
    expect(await service.tokenFor("billing")).toBe("t3");
    const first = sent[0] as Record<string, string>;
    expect(first["grant_type"]).toBe("client_credentials");
    expect(first["scope"]).toBe("nexus.billing.internal");
    expect(first["resource"]).toBe("nexus-billing");
    const publicKey = await (await import("jose")).importJWK(publicJwk, "ES256");
    const { payload } = await jwtVerify(first["client_assertion"] as string, publicKey, {
      audience: ENDPOINT,
      currentDate: new Date(1000 * 1000),
    });
    expect(payload.iss).toBe("nexus-mail");
    expect(payload.sub).toBe("nexus-mail");
    expect((payload.exp as number) - (payload.iat as number)).toBe(ASSERTION_LIFETIME_SECONDS);
  });

  it("odrzuca odpowiedź bez access_token", async () => {
    const service = await client(async () => ({ error: "invalid_client" }), () => 1000);
    await expect(service.tokenFor("billing")).rejects.toBeInstanceOf(ServiceTokenError);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
