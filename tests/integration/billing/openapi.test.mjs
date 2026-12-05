import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

const specification = JSON.parse(
  readFileSync(new URL("../../../contracts/schemas/billing/openapi.json", import.meta.url), "utf8"),
);

test("specyfikacja publiczna ma wersję OpenAPI 3.1 i tytuł składnika", () => {
  assert.match(specification.openapi, /^3\.1\.\d+$/);
  assert.equal(specification.info.title, "nexus-billing");
});

test("specyfikacja publiczna nie opisuje tras usług ani metryk", () => {
  const forbidden = Object.keys(specification.paths).filter(
    (path) => path.includes("/internal/") || path === "/metrics",
  );
  assert.deepEqual(forbidden, []);
});

test("każda trasa publiczna leży pod prefiksem /api/billing/v1/", () => {
  const outside = Object.keys(specification.paths).filter(
    (path) => !path.startsWith("/api/billing/v1/"),
  );
  assert.deepEqual(outside, []);
});
