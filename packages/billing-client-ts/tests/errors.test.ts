// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/tests/errors.test.ts
// Responsibility:   Implements errors.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import {
  BillingApiError,
  BillingNetworkError,
  createBillingClient,
  isReauthenticationRequired,
} from "../src/index.ts";
import { fakeAccessToken } from "../src/testing/index.ts";
import { newTestClient } from "./helpers.ts";

const CHECKOUT = {
  tier: "premium",
  period: "month",
  accept_terms: true,
  immediate_performance: true,
} as const;

describe("błędy i idempotencja", () => {
  it("zamienia problem RFC 9457 na BillingApiError", async () => {
    const { client } = newTestClient();
    const failure = await client
      .createCheckoutSession({ ...CHECKOUT, accept_terms: false }, { requestId: "req-1" })
      .catch((error: unknown) => error);
    expect(failure).toBeInstanceOf(BillingApiError);
    const error = failure as BillingApiError;
    expect(error.status).toBe(422);
    expect(error.requestId).toBe("req-1");
    expect(error.problem?.type).toBe("https://danaco-nexus.pl/problemy/validation-failed");
    expect(error.message).toBe("Niepoprawne dane");
  });

  it("ten sam klucz i ta sama treść zwraca tę samą odpowiedź", async () => {
    const { fake, client } = newTestClient();
    const key = "6f1c3c1e-8d4a-4a53-9a39-1d2e7f0b9c11";
    const first = await client.createCheckoutSession(CHECKOUT, { idempotencyKey: key });
    const second = await client.createCheckoutSession(CHECKOUT, { idempotencyKey: key });
    expect(second).toEqual(first);
    expect(fake.calls.map((call) => call.headers["idempotency-key"])).toEqual([key, key]);
  });

  it("ten sam klucz z inną treścią kończy się błędem klucza idempotencji", async () => {
    const { client } = newTestClient();
    const key = "6f1c3c1e-8d4a-4a53-9a39-1d2e7f0b9c12";
    await client.createTopUp({ amount_minor: 2500 }, { idempotencyKey: key });
    const failure = await client
      .createTopUp({ amount_minor: 5000 }, { idempotencyKey: key })
      .catch((error: unknown) => error as BillingApiError);
    expect((failure as BillingApiError).problem?.type).toMatch(/idempotency-key-reused$/);
  });

  it("odrzuca klucz idempotencji, który nie jest UUID", async () => {
    const { fake, client } = newTestClient();
    await expect(
      client.createTopUp({ amount_minor: 2500 }, { idempotencyKey: "nie-uuid" }),
    ).rejects.toBeInstanceOf(TypeError);
    expect(fake.calls).toHaveLength(0);
  });

  it("rozpoznaje wymóg ponownego uwierzytelnienia", async () => {
    const reauth = createBillingClient({
      baseUrl: "http://billing.test",
      getToken: () => "x",
      fetch: async () =>
        new Response(
          JSON.stringify({
            type: "https://danaco-nexus.pl/problemy/authentication-required",
            title: "Wymagane zalogowanie",
            status: 401,
            reason: "reauthentication",
            max_age: 600,
          }),
          { status: 401, headers: { "content-type": "application/problem+json" } },
        ),
    });
    const failure = await reauth
      .createTopUp({ amount_minor: 2500 })
      .catch((error: unknown) => error);
    expect(isReauthenticationRequired(failure)).toBe(true);
    expect(isReauthenticationRequired(new Error("x"))).toBe(false);
  });

  it("odrzuca token z niewłaściwym odbiorcą albo zakresem", async () => {
    const { fake } = newTestClient();
    const wrongAudience = createBillingClient({
      baseUrl: "http://billing.test",
      getToken: () => fakeAccessToken({ aud: "nexus-mail" }),
      fetch: fake.fetch,
    });
    const readOnly = createBillingClient({
      baseUrl: "http://billing.test",
      getToken: () => fakeAccessToken({ scope: "nexus.billing.read" }),
      fetch: fake.fetch,
    });
    await expect(wrongAudience.getSubscription()).rejects.toMatchObject({ status: 403 });
    await expect(readOnly.getSubscription()).resolves.toBeDefined();
    await expect(readOnly.createTopUp({ amount_minor: 2500 })).rejects.toMatchObject({
      status: 403,
    });
  });

  it("zgłasza błąd sieci jako BillingNetworkError z przyczyną", async () => {
    const offline = createBillingClient({
      baseUrl: "http://billing.test",
      getToken: () => "x",
      fetch: async () => {
        throw new TypeError("fetch failed");
      },
    });
    const failure = await offline.getCredits().catch((error: unknown) => error);
    expect(failure).toBeInstanceOf(BillingNetworkError);
    expect((failure as BillingNetworkError).cause).toBeInstanceOf(TypeError);
  });

  it("obsługuje odpowiedź błędu bez treści JSON", async () => {
    const broken = createBillingClient({
      baseUrl: "http://billing.test",
      getToken: () => "x",
      fetch: async () =>
        new Response("<html>", { status: 502, headers: { "content-type": "text/html" } }),
    });
    const failure = (await broken.getCredits().catch((error: unknown) => error)) as BillingApiError;
    expect(failure.problem).toBeNull();
    expect(failure.message).toBe("nexus-billing odpowiedział statusem 502");
  });

  it("obsługuje uszkodzony JSON w treści błędu", async () => {
    const broken = createBillingClient({
      baseUrl: "http://billing.test/",
      getToken: () => "x",
      fetch: async () =>
        new Response("{", { status: 500, headers: { "content-type": "application/json" } }),
    });
    const failure = (await broken.getCredits().catch((error: unknown) => error)) as BillingApiError;
    expect(failure.problem).toBeNull();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
