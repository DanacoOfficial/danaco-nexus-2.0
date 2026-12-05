// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/ai-builder-ui/src/api-url.test.ts
// Responsibility:   Implements api-url.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { expect, test } from "vitest";

import { BUILDER_API_PREFIX, builderApiUrl } from "./api-url.ts";

test("dodaje prefiks API do ścieżki", () => {
  expect(builderApiUrl("/sites")).toBe(`${BUILDER_API_PREFIX}/sites`);
});

test("odrzuca ścieżkę bez wiodącego ukośnika", () => {
  expect(() => builderApiUrl("sites")).toThrow(/pojedynczego znaku/);
});

test("odrzuca adres protokołowo względny", () => {
  expect(() => builderApiUrl("//obcy.example/sites")).toThrow(/pojedynczego znaku/);
});

test("odrzuca segment wychodzący poza prefiks", () => {
  expect(() => builderApiUrl("/sites/../../admin")).toThrow(/"\.\."/);
});

test("zachowuje podobne do kropek nazwy plików", () => {
  expect(builderApiUrl("/sites/a..b")).toBe(`${BUILDER_API_PREFIX}/sites/a..b`);
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
