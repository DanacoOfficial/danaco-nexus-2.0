import { describe, expect, it } from "vitest";
import { generateSchema } from "../scripts/schema-source.ts";
import { specOperations } from "./helpers.ts";
import { readFileSync } from "node:fs";

describe("specyfikacja tras klienta", () => {
  it("wszystkie trasy leżą pod /api/billing/v1/ i żadna nie jest trasą usługi", () => {
    for (const { path } of specOperations()) {
      expect(path.startsWith("/api/billing/v1/")).toBe(true);
      expect(path).not.toContain("/internal/");
    }
  });

  it("każde POST zmieniające stan wymaga Idempotency-Key", () => {
    const required = specOperations()
      .filter((operation) => operation.method === "post" && operation.idempotencyKey === "required")
      .map((operation) => operation.operationId);
    expect(required).toEqual(
      expect.arrayContaining([
        "createCheckoutSession",
        "syncCheckoutSession",
        "changePlan",
        "createPortalSession",
        "createTopUp",
        "recordFunnelSource",
      ]),
    );
  });

  it("wygenerowane typy są zgodne ze specyfikacją", async () => {
    const committed = readFileSync(new URL("../src/generated/schema.ts", import.meta.url), "utf8");
    expect(await generateSchema()).toBe(committed);
  });
});
