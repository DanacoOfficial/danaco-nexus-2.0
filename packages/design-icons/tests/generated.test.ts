// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-icons/tests/generated.test.ts
// Responsibility:   Implements generated.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { buildGeneratedFiles, writeGeneratedFiles } from "../src/generator/generate.ts";
import { buildSprite, SPRITE_ID_PREFIX } from "../src/generator/sprite.ts";
import { loadCatalog } from "../src/generator/catalog.ts";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");

describe("pliki generowane", () => {
  it("zatwierdzone pliki są zgodne z wynikiem generatora (polecenie generate)", () => {
    for (const [relativePath, content] of buildGeneratedFiles(packageDir)) {
      expect(readFileSync(join(packageDir, relativePath), "utf8"), relativePath).toBe(content);
    }
  });

  it("writeGeneratedFiles zapisuje wszystkie pliki w podanym katalogu", () => {
    const dir = mkdtempSync(join(tmpdir(), "design-icons-gen-"));
    try {
      cpSync(join(packageDir, "svg"), join(dir, "svg"), { recursive: true });
      cpSync(join(packageDir, "icons.json"), join(dir, "icons.json"));
      const written = writeGeneratedFiles(dir);
      expect(written).toEqual([
        "sprite.svg",
        "src/generated/icon-nodes.ts",
        "src/generated/react-icons.ts",
      ]);
      for (const file of written) {
        expect(existsSync(join(dir, file))).toBe(true);
      }
    } finally {
      rmSync(dir, { recursive: true, force: true });
    }
  });
});

describe("sprite.svg", () => {
  const icons = loadCatalog(packageDir);
  const sprite = buildSprite(icons);

  it("zawiera po jednym symbolu na ikonę", () => {
    expect(sprite.match(/<symbol /g)).toHaveLength(icons.length);
    for (const { entry } of icons) {
      expect(sprite).toContain(`id="${SPRITE_ID_PREFIX}${entry.name}"`);
    }
  });

  it("symbole mają viewBox 24 i obrys currentColor", () => {
    expect(sprite).toContain('viewBox="0 0 24 24" fill="none" stroke="currentColor"');
    expect(sprite.startsWith('<svg xmlns="http://www.w3.org/2000/svg" hidden>')).toBe(true);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
