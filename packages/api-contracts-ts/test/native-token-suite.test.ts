// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/test/native-token-suite.test.ts
// Responsibility:   Implements native-token-suite.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { exportJWK, generateKeyPair, SignJWT, type CryptoKey } from "jose";
import type { Server } from "node:http";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import {
  assertNativeToken,
  JwksCache,
  nativeTokenViolations,
  TokenVerifier,
  type ContractCase,
  type ContractResponse,
  type NativeTokenTarget,
} from "../src/index.js";
import { baseUrl, createReferenceServer } from "./reference-service.js";

const ISSUER = "https://identity.example";
const PATH = "/api/ref/v1/native/whoami";

let privateKey: CryptoKey;
let server: Server;

async function bearer(azp: string) {
  const token = await new SignJWT({ scope: "nexus.ref", azp })
    .setProtectedHeader({ alg: "ES256", kid: "k1", typ: "at+jwt" })
    .setIssuer(ISSUER)
    .setAudience("nexus-ref")
    .setSubject("account-1")
    .setIssuedAt()
    .setExpirationTime("5m")
    .sign(privateKey);
  return { Authorization: `Bearer ${token}` };
}

beforeAll(async () => {
  const pair = await generateKeyPair("ES256", { extractable: true });
  privateKey = pair.privateKey;
  const jwk = { ...(await exportJWK(pair.publicKey)), kid: "k1", alg: "ES256" };
  const verifier = new TokenVerifier({
    issuer: ISSUER,
    audience: "nexus-ref",
    jwks: new JwksCache("https://identity.example/jwks", async () => ({ keys: [jwk] })),
  });
  server = createReferenceServer(verifier);
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  vi.spyOn(console, "error").mockImplementation(() => undefined);
});

afterAll(() => {
  server.close();
});

async function send(request: ContractCase): Promise<ContractResponse> {
  const response = await fetch(baseUrl(server) + request.path, { method: request.method, headers: request.headers ?? {} });
  const text = await response.text();
  return {
    status: response.status,
    headers: Object.fromEntries(response.headers.entries()),
    body: text === "" ? null : JSON.parse(text),
    text,
  };
}

async function buildTarget(acceptedAzp = "nexus-home-android", rejectedAzp = "nexus-ref-web"): Promise<NativeTokenTarget> {
  return {
    send,
    nativeAccepted: { method: "GET", path: PATH, headers: await bearer(acceptedAzp) },
    webClientRejected: { method: "GET", path: PATH, headers: await bearer(rejectedAzp) },
  };
}

describe("zestaw trybu tokenowego", () => {
  it("usługa wzorcowa go spełnia", async () => {
    await assertNativeToken(await buildTarget());
  });

  it("czerwieni się, gdy token klienta natywnego jest odrzucony", async () => {
    const issues = await nativeTokenViolations(await buildTarget("nexus-ref-web"));
    expect(issues.some((issue) => issue.includes("odrzucony"))).toBe(true);
  });

  it("czerwieni się, gdy token klienta przeglądarkowego jest przyjęty", async () => {
    const target = await buildTarget("nexus-home-android", "nexus-home-ios");
    expect((await nativeTokenViolations(target)).some((issue) => issue.includes("zamiast 401"))).toBe(true);
    await expect(assertNativeToken(target)).rejects.toThrow("naruszenia trybu tokenowego");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
