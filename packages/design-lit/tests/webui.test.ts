// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-lit/tests/webui.test.ts
// Responsibility:   Implements webui.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { beforeAll, describe, expect, it } from "vitest";
import { buildWebui, CHROMIUM_LIT_EXPORTS, CHROMIUM_LIT_URL } from "../scripts/webui-bundle.ts";

const source = (path: string): string => fileURLToPath(new URL(path, import.meta.url));

describe("wariant webui", () => {
  let bundle = "";

  beforeAll(async () => {
    const file = join(mkdtempSync(join(tmpdir(), "nexus-lit-")), "nexus-lit.webui.js");
    await buildWebui(source("../src/index.ts"), file, {
      "@nexus/design-icons/lit": source("../../design-icons/src/lit/index.ts"),
      "@nexus/design-styles": source("../../design-styles/src/index.ts"),
    });
    bundle = readFileSync(file, "utf8");
  }, 60_000);

  it("nie zawiera kodu Lit (ReactiveElement = 0)", () => {
    expect(bundle.match(/ReactiveElement/g)?.length ?? 0).toBe(0);
  });

  it("importuje Lit wyłącznie z adresu Chromium", () => {
    const imports = [...bundle.matchAll(/^import\s*\{([^}]*)\}\s*from\s*"([^"]+)";?$/gm)];
    expect(imports.length).toBeGreaterThan(0);
    expect(bundle.match(/^import\s/gm)?.length).toBe(imports.length);
    for (const [, , specifier] of imports) expect(specifier).toBe(CHROMIUM_LIT_URL);
  });

  it("używa tylko nazw, które Chromium wyprowadza z lit.rollup.js", () => {
    const names = [...bundle.matchAll(/^import\s*\{([^}]*)\}\s*from/gm)]
      .flatMap(([, list]) => (list ?? "").split(","))
      .map((name) => name.trim().split(/\s+as\s+/)[0] ?? "")
      .filter(Boolean);
    expect(names.length).toBeGreaterThan(0);
    for (const name of names) expect(CHROMIUM_LIT_EXPORTS, name).toContain(name);
  });

  it("udostępnia klasy elementów i rejestruje je", () => {
    expect(bundle).toMatch(/export \{[^}]*NxButton[^}]*\}/);
    expect(bundle).toContain("customElements.define(tag, constructor)");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
