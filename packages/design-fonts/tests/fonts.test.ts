// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-fonts/tests/fonts.test.ts
// Responsibility:   Implements fonts.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { existsSync, readFileSync, statSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const css = readFileSync(resolve(packageDir, "fonts.css"), "utf8");
const faces = [...css.matchAll(/@font-face\s*{([^}]*)}/g)].map((match) => match[1] ?? "");

describe("fonts.css", () => {
  it("deklaruje trzy kroje", () => {
    const families = faces.map((face) => /font-family:\s*"([^"]+)"/.exec(face)?.[1]);
    expect(families).toEqual(["Inter Variable", "Figtree", "Cascadia Code"]);
  });

  it("każda deklaracja ma font-display: swap, zakres wag i zakres znaków", () => {
    for (const face of faces) {
      expect(face).toMatch(/font-display:\s*swap;/);
      expect(face).toMatch(/font-weight:\s*\d{3} \d{3};/);
      expect(face).toMatch(/unicode-range:/);
    }
  });

  it("zakresy znaków obejmują polskie znaki diakrytyczne", () => {
    const polish = Array.from("ąćęłńóśźżĄĆĘŁŃÓŚŹŻ", (char) => char.codePointAt(0) ?? 0);
    for (const face of faces) {
      const ranges = [...face.matchAll(/U\+([0-9A-F]+)(?:-([0-9A-F]+))?/g)].map((match) => [
        parseInt(match[1] ?? "0", 16),
        parseInt(match[2] ?? match[1] ?? "0", 16),
      ]);
      for (const code of polish) {
        expect(ranges.some(([from, to]) => code >= (from ?? 0) && code <= (to ?? 0))).toBe(true);
      }
    }
  });

  it("wskazuje istniejące pliki woff2 z poprawnym nagłówkiem", () => {
    const urls = [...css.matchAll(/url\("\.\/([^"]+)"\)/g)].map((match) => match[1] ?? "");
    expect(urls).toHaveLength(3);
    for (const url of urls) {
      const file = resolve(packageDir, url);
      expect(existsSync(file)).toBe(true);
      expect(readFileSync(file).subarray(0, 4).toString("latin1")).toBe("wOF2");
      expect(statSync(file).size).toBeGreaterThan(10_000);
    }
  });
});

describe("package.json", () => {
  const manifest = JSON.parse(readFileSync(resolve(packageDir, "package.json"), "utf8")) as {
    name: string;
    exports: Record<string, string>;
    files: string[];
  };

  it("udostępnia fonts.css i woff2 zgodnie z wykazem nazw", () => {
    expect(manifest.name).toBe("@nexus/design-fonts");
    expect(manifest.exports["./fonts.css"]).toBe("./fonts.css");
    expect(manifest.exports["./woff2/*"]).toBe("./woff2/*");
  });

  it("pakuje licencję OFL", () => {
    expect(manifest.files).toContain("OFL.txt");
    expect(readFileSync(resolve(packageDir, "OFL.txt"), "utf8")).toContain("SIL OPEN FONT LICENSE");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
