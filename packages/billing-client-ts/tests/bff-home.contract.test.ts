// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/tests/bff-home.contract.test.ts
// Responsibility:   Implements bff-home.contract.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { createBillingClient } from "../src/index.ts";
import type { BillingClient, CheckoutRequest } from "../src/index.ts";
import { createFakeBilling, fakeAccessToken } from "../src/testing/index.ts";

interface PlanBff {
  checkout: (userToken: string, body: unknown) => Promise<{ status: number; body: unknown }>;
}

function createPlanBff(fakeFetch: typeof fetch): PlanBff {
  const clientFor = (userToken: string): BillingClient =>
    createBillingClient({
      baseUrl: "http://billing.test",
      getToken: () => userToken,
      fetch: fakeFetch,
    });

  return {
    async checkout(userToken, body) {
      const request = body as Partial<CheckoutRequest>;
      if (request.accept_terms !== true) return { status: 422, body: { error: "validation-failed" } };
      const session = await clientFor(userToken).createCheckoutSession(request as CheckoutRequest);
      return { status: 200, body: session };
    },
  };
}

describe("kontrakt BFF Nexus Home (plan i płatności) przeciw atrapie nexus-billing", () => {
  const checkoutBody = {
    tier: "premium",
    period: "year",
    coupon: "WITAJ10",
    accept_terms: true,
    immediate_performance: true,
  };

  it("POST plan/checkout przekazuje pełne ciało bez zmian z aud=nexus-billing i Idempotency-Key", async () => {
    const fake = createFakeBilling();
    const bff = createPlanBff(fake.fetch);

    const result = await bff.checkout(
      fakeAccessToken({ scope: "nexus.billing.write" }),
      checkoutBody,
    );

    expect(result.status).toBe(200);
    expect(fake.calls).toHaveLength(1);
    const call = fake.calls[0]!;
    expect(call.method).toBe("POST");
    expect(call.path).toBe("/api/billing/v1/checkout-sessions");
    expect(call.body).toEqual(checkoutBody);
    expect(call.headers["idempotency-key"]).toMatch(/^[0-9a-f-]{36}$/);
    expect(call.headers["x-request-id"]).toBeTruthy();
  });

  it("bez accept_terms BFF zwraca 422 i nie woła nexus-billing", async () => {
    const fake = createFakeBilling();
    const result = await createPlanBff(fake.fetch).checkout(fakeAccessToken(), {
      ...checkoutBody,
      accept_terms: false,
    });
    expect(result.status).toBe(422);
    expect(fake.calls).toHaveLength(0);
  });

  it("token innej usługi jest odrzucany przez nexus-billing", async () => {
    const fake = createFakeBilling();
    const bff = createPlanBff(fake.fetch);
    await expect(
      bff.checkout(fakeAccessToken({ aud: "nexus-home" }), checkoutBody),
    ).rejects.toMatchObject({
      status: 403,
    });
  });

  it("niedostępny nexus-billing kończy się błędem sieci, który BFF może zamienić na degraded", async () => {
    const bff = createPlanBff(async () => {
      throw new TypeError("fetch failed");
    });
    await expect(bff.checkout(fakeAccessToken(), checkoutBody)).rejects.toMatchObject({
      name: "BillingNetworkError",
    });
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
