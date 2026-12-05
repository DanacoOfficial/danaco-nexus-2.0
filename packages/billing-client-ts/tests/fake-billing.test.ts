// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/tests/fake-billing.test.ts
// Responsibility:   Implements fake-billing.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { createBillingClient } from "../src/index.ts";
import { createFakeBilling, fakeAccessToken } from "../src/testing/index.ts";
import { newTestClient } from "./helpers.ts";

describe("atrapa nexus-billing", () => {
  it("odrzuca nieznaną trasę i trasę poza prefiksem", async () => {
    const { fake } = newTestClient();
    const outside = await fake.fetch("http://billing.test/inne", { method: "GET" });
    const unknown = await fake.fetch(new URL("http://billing.test/api/billing/v1/nic"), {
      method: "GET",
    });
    expect([outside.status, unknown.status]).toEqual([404, 404]);
  });

  it("przyjmuje żądanie przekazane jako obiekt Request", async () => {
    const { fake } = newTestClient();
    const response = await fake.fetch(new Request("http://billing.test/api/billing/v1/catalog"));
    expect(response.status).toBe(200);
  });

  it("żąda tokenu z poprawnym formatem", async () => {
    const { fake } = newTestClient();
    const missing = await fake.fetch("http://billing.test/api/billing/v1/credits");
    const malformed = await fake.fetch("http://billing.test/api/billing/v1/credits", {
      headers: { Authorization: "Bearer a.%%%.c" },
    });
    expect([missing.status, malformed.status]).toEqual([401, 401]);
  });

  it("żąda Idempotency-Key w POST", async () => {
    const { fake } = newTestClient();
    const response = await fake.fetch("http://billing.test/api/billing/v1/top-ups", {
      method: "POST",
      headers: { Authorization: `Bearer ${fakeAccessToken()}` },
      body: JSON.stringify({ amount_minor: 2500 }),
    });
    expect(response.status).toBe(400);
  });

  it("zwraca błędy domenowe tras", async () => {
    const { client } = newTestClient();
    await expect(client.validateCoupon("NIEZNANY")).rejects.toMatchObject({ status: 422 });
    await expect(client.getInvoice("in_brak")).rejects.toMatchObject({ status: 404 });
    await expect(client.createTopUp({ amount_minor: 1 })).rejects.toMatchObject({ status: 422 });
    await expect(
      client.previewPlanChange({ tier: "nieznany" as "free", period: "month" }),
    ).rejects.toMatchObject({ status: 422 });
    await expect(
      client.changePlan({ tier: "premium", period: "month", token: "stale" }),
    ).rejects.toMatchObject({ status: 409 });
    await expect(
      client.createCheckoutSession({
        tier: "premium",
        period: "month",
        accept_terms: true,
      } as never),
    ).rejects.toMatchObject({ status: 422 });
  });

  it("reset czyści zapisane wywołania i odpowiedzi idempotentne", async () => {
    const { fake, client } = newTestClient();
    await client.getCredits();
    fake.reset();
    expect(fake.calls).toEqual([]);
  });

  it("sprawdza odbiorcę ustawionego w opcjach", async () => {
    const fake = createFakeBilling({ audience: "nexus-wallet-test" });
    const client = createBillingClient({
      baseUrl: "http://billing.test",
      getToken: () => fakeAccessToken({ aud: "nexus-wallet-test" }),
      fetch: fake.fetch,
      newRequestId: () => "staly-identyfikator",
    });
    await client.getWalletSummary();
    expect(fake.calls[0]?.headers["x-request-id"]).toBe("staly-identyfikator");
  });

  it("przerwanie żądania przez signal kończy się błędem sieci", async () => {
    const { client } = newTestClient();
    const controller = new AbortController();
    controller.abort();
    const failure = await client
      .getCredits({ signal: controller.signal })
      .catch((error: unknown) => error);
    expect(failure).toBeInstanceOf(Error);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
