// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/test/contract-suite.test.ts
// Responsibility:   Implements contract-suite.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { exportJWK, generateKeyPair, SignJWT, type CryptoKey } from "jose";
import type { Server } from "node:http";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import {
  assertContract,
  contractViolations,
  JwksCache,
  serverErrorViolations,
  TokenVerifier,
  type ContractCase,
  type ContractResponse,
  type ContractTarget,
} from "../src/index.js";
import { baseUrl, createReferenceServer, referenceOpenApi } from "./reference-service.js";

const ISSUER = "https://identity.example";
const AUDIENCE = "nexus-ref";
const PREFIX = "/api/ref/v1";

let privateKey: CryptoKey;
let server: Server;

async function bearer(scope = "nexus.ref", claims: Record<string, unknown> = {}, sub = "account-1") {
  const token = await new SignJWT({ scope, client_id: "app", ...claims })
    .setProtectedHeader({ alg: "ES256", kid: "k1", typ: "at+jwt" })
    .setIssuer(ISSUER)
    .setAudience(AUDIENCE)
    .setSubject(sub)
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
    audience: AUDIENCE,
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
  const hasBody = request.json !== undefined;
  const response = await fetch(baseUrl(server) + request.path, {
    method: request.method,
    headers: { ...(hasBody ? { "Content-Type": "application/json" } : {}), ...request.headers },
    ...(hasBody ? { body: JSON.stringify(request.json) } : {}),
  });
  const text = await response.text();
  return {
    status: response.status,
    headers: Object.fromEntries(response.headers.entries()),
    body: text === "" ? null : JSON.parse(text),
    text,
  };
}

async function buildTarget(unlistedInternalRoute = false): Promise<ContractTarget> {
  return {
    send,
    openapi: referenceOpenApi(unlistedInternalRoute),
    unauthenticated: { method: "GET", path: `${PREFIX}/items/item-1` },
    forbidden: { method: "GET", path: `${PREFIX}/admin`, headers: await bearer() },
    missing: { method: "GET", path: `${PREFIX}/nie-ma-takiej-trasy`, headers: await bearer() },
    invalid: { method: "POST", path: `${PREFIX}/items`, headers: await bearer(), json: { name: "" } },
    serverError: { method: "GET", path: `${PREFIX}/failure`, headers: await bearer() },
    otherAccountResource: {
      method: "GET",
      path: `${PREFIX}/items/item-1`,
      headers: await bearer("nexus.ref", {}, "account-2"),
    },
    exceptionMarker: "secret-internal-detail",
    freeAccountPremium: { method: "GET", path: `${PREFIX}/premium/report`, headers: await bearer("nexus.ref", { plan: "free" }) },
  };
}

describe("test kontraktowy wspólny", () => {
  it("usługa wzorcowa spełnia kontrakt", async () => {
    await assertContract(await buildTarget());
  });

  it("trasa wewnętrzna bez x-nexus-clients zapala kontrolę jakości na czerwono", async () => {
    await expect(assertContract(await buildTarget(true))).rejects.toThrow(/x-nexus-clients/);
  });

  it("usługa wzorcowa przyjmuje klienta z listy i odrzuca obcego", async () => {
    const path = `${PREFIX}/internal/ping`;
    const listed = await send({ method: "GET", path, headers: await bearer("nexus.ref.internal", { client_id: "nexus-platform-service" }) });
    const foreign = await send({ method: "GET", path, headers: await bearer("nexus.ref.internal", { client_id: "obcy" }) });
    expect([listed.status, foreign.status]).toEqual([200, 403]);
  });

  it("wykrywa wyciek treści wyjątku i zły status", async () => {
    const target = await buildTarget();
    const leaking: ContractTarget = {
      ...target,
      send: async () => ({ status: 500, headers: {}, body: {}, text: "Traceback secret-internal-detail" }),
    };
    expect((await contractViolations(leaking)).some((issue) => issue.includes("zamiast 401"))).toBe(true);
    expect(await serverErrorViolations(leaking)).toContain("odpowiedź 500 zawiera treść wyjątku");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
