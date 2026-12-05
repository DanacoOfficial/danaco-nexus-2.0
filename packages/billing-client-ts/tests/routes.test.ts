// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/tests/routes.test.ts
// Responsibility:   Implements routes.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { newTestClient, specOperations, UUID_PATTERN } from "./helpers.ts";

type Invocation = (client: ReturnType<typeof newTestClient>["client"]) => Promise<unknown>;

const CHECKOUT = {
  tier: "premium",
  period: "month",
  coupon: "WITAJ10",
  accept_terms: true,
  immediate_performance: true,
} as const;

const INVOCATIONS: Record<string, Invocation> = {
  getCatalog: (c) => c.getCatalog(),
  getSubscription: (c) => c.getSubscription(),
  createCheckoutSession: (c) => c.createCheckoutSession(CHECKOUT),
  syncCheckoutSession: (c) => c.syncCheckoutSession("cs_test_1"),
  previewPlanChange: (c) => c.previewPlanChange({ tier: "premium", period: "year" }),
  changePlan: (c) => c.changePlan({ tier: "premium", period: "year", token: "preview-token" }),
  createPortalSession: (c) => c.createPortalSession({ flow: "payment_method_update" }),
  validateCoupon: (c) => c.validateCoupon("WITAJ10"),
  listInvoices: (c) => c.listInvoices({ refresh: true, limit: 20 }),
  getInvoice: (c) => c.getInvoice("in_0001"),
  listTransactions: (c) => c.listTransactions({ kind: "top_up", limit: 10 }),
  getCredits: (c) => c.getCredits(),
  listCreditLedger: (c) => c.listCreditLedger({ cursor: "abc", limit: 50 }),
  createTopUp: (c) => c.createTopUp({ amount_minor: 5000 }),
  listPaymentMethods: (c) => c.listPaymentMethods(),
  getWalletSummary: (c) => c.getWalletSummary(),
  recordFunnelSource: (c) => c.recordFunnelSource({ source: "premium-page" }),
};

describe("trasy klienta 2.4.1", () => {
  const operations = specOperations();

  it("specyfikacja opisuje wszystkie 17 tras tabeli „Trasy klienta”", () => {
    expect(operations).toHaveLength(17);
    expect(operations.map((operation) => operation.operationId).sort()).toEqual(
      Object.keys(INVOCATIONS).sort(),
    );
  });

  it.each(operations)("$operationId woła $method $path", async (operation) => {
    const { fake, client } = newTestClient();
    await INVOCATIONS[operation.operationId]?.(client);

    expect(fake.calls).toHaveLength(1);
    const call = fake.calls[0]!;
    expect(call.status).toBeLessThan(300);
    expect(call.method).toBe(operation.method.toUpperCase());
    const template = new RegExp(`^${operation.path.replace(/\{[^}]+\}/g, "[^/]+")}$`);
    expect(call.path).toMatch(template);
    expect(call.headers["x-request-id"]).toBeTruthy();
    if (operation.operationId === "getCatalog") {
      expect(call.headers["authorization"]).toBeUndefined();
    } else {
      expect(call.headers["authorization"]).toMatch(/^Bearer .+/);
    }
    if (operation.method === "post") {
      expect(call.headers["idempotency-key"]).toMatch(UUID_PATTERN);
    } else {
      expect(call.headers["idempotency-key"]).toBeUndefined();
    }
  });

  it("przekazuje parametry zapytania list", async () => {
    const { fake, client } = newTestClient();
    await client.listInvoices({ refresh: true, limit: 20 });
    await client.listTransactions({ kind: "refund", from: "2026-01-01T00:00:00Z" });
    expect(fake.calls[0]?.query).toEqual({ refresh: "1", limit: "20" });
    expect(fake.calls[1]?.query).toEqual({ kind: "refund", from: "2026-01-01T00:00:00Z" });
  });

  it("koduje identyfikatory w ścieżce", async () => {
    const { fake, client } = newTestClient();
    await client.getInvoice("in/../x").catch(() => undefined);
    expect(fake.calls[0]?.path).toBe("/api/billing/v1/invoices/in%2F..%2Fx");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
