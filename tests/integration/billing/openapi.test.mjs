// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/integration/billing/openapi.test.mjs
// Responsibility:   Implements openapi.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl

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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
