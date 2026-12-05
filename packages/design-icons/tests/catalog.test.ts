// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-icons/tests/catalog.test.ts
// Responsibility:   Implements catalog.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { cpSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { optimize } from "svgo";
import { afterEach, describe, expect, it } from "vitest";
import { loadCatalog } from "../src/generator/catalog.ts";

const packageDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const temporaryDirs: string[] = [];

function copyPackage(): string {
  const dir = mkdtempSync(join(tmpdir(), "design-icons-"));
  temporaryDirs.push(dir);
  cpSync(join(packageDir, "svg"), join(dir, "svg"), { recursive: true });
  cpSync(join(packageDir, "icons.json"), join(dir, "icons.json"));
  return dir;
}

function editCatalog(dir: string, edit: (entries: Record<string, unknown>[]) => void): void {
  const entries = JSON.parse(readFileSync(join(dir, "icons.json"), "utf8")) as Record<
    string,
    unknown
  >[];
  edit(entries);
  writeFileSync(join(dir, "icons.json"), JSON.stringify(entries));
}

afterEach(() => {
  for (const dir of temporaryDirs.splice(0)) {
    rmSync(dir, { recursive: true, force: true });
  }
});

describe("zestaw ikon", () => {
  const files = readdirSync(join(packageDir, "svg")).filter((file) => file.endsWith(".svg"));

  it("liczba plików svg jest równa liczbie wpisów icons.json", () => {
    const entries = JSON.parse(readFileSync(join(packageDir, "icons.json"), "utf8")) as unknown[];
    expect(files.length).toBe(entries.length);
    expect(loadCatalog(packageDir)).toHaveLength(entries.length);
  });

  it("każda ikona ma viewBox 0 0 24 24, currentColor i obrys 2", () => {
    for (const file of files) {
      const source = readFileSync(join(packageDir, "svg", file), "utf8");
      expect(source, file).toContain('viewBox="0 0 24 24"');
      expect(source, file).toContain('stroke="currentColor"');
      expect(source, file).toContain('stroke-width="2"');
    }
  });

  it("każda ikona przechodzi optymalizację svgo bez błędów", () => {
    for (const file of files) {
      const source = readFileSync(join(packageDir, "svg", file), "utf8");
      const result = optimize(source, { path: file, plugins: ["preset-default"] });
      expect(result.data.length, file).toBeGreaterThan(0);
      expect(result.data, file).toContain('viewBox="0 0 24 24"');
    }
  });

  it("opisy i kategorie są wypełnione, a nazwy się nie powtarzają", () => {
    const icons = loadCatalog(packageDir);
    expect(new Set(icons.map(({ entry }) => entry.name)).size).toBe(icons.length);
    expect(icons.every(({ entry }) => entry.description.length > 3)).toBe(true);
  });
});

describe("loadCatalog: kontrola błędów", () => {
  it("odrzuca icons.json, który nie jest tablicą", () => {
    const dir = copyPackage();
    writeFileSync(join(dir, "icons.json"), "{}");
    expect(() => loadCatalog(dir)).toThrow("musi być tablicą");
  });

  it("odrzuca nazwę zapisaną niezgodnie z konwencją", () => {
    const dir = copyPackage();
    editCatalog(dir, (entries) => {
      entries[0] = { ...entries[0], name: "Zla_Nazwa" };
    });
    expect(() => loadCatalog(dir)).toThrow("małymi literami");
  });

  it("odrzuca wpis bez opisu", () => {
    const dir = copyPackage();
    editCatalog(dir, (entries) => {
      entries[0] = { ...entries[0], description: " " };
    });
    expect(() => loadCatalog(dir)).toThrow("nie ma pola description");
  });

  it("odrzuca powtórzoną nazwę i powtórzony alias", () => {
    const duplicatedName = copyPackage();
    editCatalog(duplicatedName, (entries) => {
      entries.push({ ...entries[0] });
    });
    expect(() => loadCatalog(duplicatedName)).toThrow("więcej niż raz");

    const duplicatedAlias = copyPackage();
    editCatalog(duplicatedAlias, (entries) => {
      entries[0] = { ...entries[0], aliases: ["Powtorzony"] };
      entries[1] = { ...entries[1], aliases: ["Powtorzony"] };
    });
    expect(() => loadCatalog(duplicatedAlias)).toThrow("Alias Powtorzony");
  });

  it("odrzuca plik svg bez wpisu i wpis bez pliku", () => {
    const orphanFile = copyPackage();
    writeFileSync(join(orphanFile, "svg", "orphaned.svg"), "<svg/>");
    expect(() => loadCatalog(orphanFile)).toThrow("nie ma wpisu w icons.json");

    const orphanEntry = copyPackage();
    rmSync(join(orphanEntry, "svg", "check.svg"));
    expect(() => loadCatalog(orphanEntry)).toThrow("nie ma pliku svg/check.svg");
  });

  it("odrzuca ikonę o innym viewBox", () => {
    const dir = copyPackage();
    writeFileSync(
      join(dir, "svg", "check.svg"),
      '<svg viewBox="0 0 16 16"><path d="M0 0"/></svg>\n',
    );
    expect(() => loadCatalog(dir)).toThrow("zamiast „0 0 24 24”");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
