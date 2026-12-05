// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/index.test.ts
// Responsibility:   Implements index.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { THEMES, isTheme } from "../src/index.js";

describe("isTheme", () => {
  it.each(THEMES)("przyjmuje motyw %s", (theme) => {
    expect(isTheme(theme)).toBe(true);
  });

  it.each(["sepia", "", 3, null, undefined])("odrzuca wartość %s", (value) => {
    expect(isTheme(value)).toBe(false);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
