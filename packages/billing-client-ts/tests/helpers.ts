// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-client-ts/tests/helpers.ts
// Responsibility:   Implements helpers.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import { createBillingClient } from "../src/index.ts";
import { createFakeBilling, fakeAccessToken } from "../src/testing/index.ts";
import type { FakeBilling } from "../src/testing/index.ts";

export const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export interface SpecOperation {
  operationId: string;
  method: "get" | "post";
  path: string;
  idempotencyKey: "required" | "optional" | "none";
}

export const specification = JSON.parse(
  readFileSync(new URL("../spec/billing-client.openapi.json", import.meta.url), "utf8"),
) as {
  paths: Record<string, Record<string, { operationId: string; parameters: { $ref?: string }[] }>>;
};

export function specOperations(): SpecOperation[] {
  return Object.entries(specification.paths).flatMap(([path, methods]) =>
    Object.entries(methods).map(([method, operation]) => {
      const refs = operation.parameters.map((parameter) => parameter.$ref ?? "");
      const idempotencyKey = refs.some((ref) => ref.endsWith("IdempotencyKeyRequired"))
        ? "required"
        : refs.some((ref) => ref.endsWith("IdempotencyKeyOptional"))
          ? "optional"
          : "none";
      return {
        operationId: operation.operationId,
        method: method as "get" | "post",
        path,
        idempotencyKey,
      };
    }),
  );
}

export function newTestClient(scope = "nexus.billing"): {
  fake: FakeBilling;
  client: ReturnType<typeof createBillingClient>;
} {
  const fake = createFakeBilling();
  const client = createBillingClient({
    baseUrl: "http://billing.test",
    getToken: () => fakeAccessToken({ scope }),
    fetch: fake.fetch,
  });
  return { fake, client };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
