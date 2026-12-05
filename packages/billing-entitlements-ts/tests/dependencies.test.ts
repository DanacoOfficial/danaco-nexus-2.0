// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-entitlements-ts/tests/dependencies.test.ts
// Responsibility:   Implements dependencies.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readdirSync, readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const packageRoot = new URL("../", import.meta.url);

describe("niezależność od pakietów agenta", () => {
  it("package.json nie deklaruje zależności @nexus/agent*", () => {
    const manifest = JSON.parse(readFileSync(new URL("package.json", packageRoot), "utf8")) as
      Record<string, unknown>;
    const declared = ["dependencies", "devDependencies", "peerDependencies", "optionalDependencies"]
      .flatMap((section) => Object.keys((manifest[section] ?? {}) as Record<string, string>));
    expect(declared.filter((name) => name.startsWith("@nexus/agent"))).toEqual([]);
  });

  it("kod źródłowy nie importuje @nexus/agent*", () => {
    const sourceDir = new URL("src/", packageRoot);
    for (const file of readdirSync(sourceDir)) {
      const content = readFileSync(new URL(file, sourceDir), "utf8");
      expect(content, file).not.toMatch(/@nexus\/agent/);
    }
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
