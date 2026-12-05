// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-icons/src/generator/catalog.ts
// Responsibility:   Implements catalog.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { parseSvg, type IconNode } from "../svg.ts";

export interface CatalogEntry {
  readonly name: string;
  readonly category: string;
  readonly description: string;
  readonly origin: string;
  readonly aliases?: readonly string[];
}

export interface CatalogIcon {
  readonly entry: CatalogEntry;
  readonly nodes: readonly IconNode[];
}

const NAME_PATTERN = /^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$/;
const EXPECTED_VIEW_BOX = "0 0 24 24";

function readEntries(packageDir: string): CatalogEntry[] {
  const parsed: unknown = JSON.parse(readFileSync(join(packageDir, "icons.json"), "utf8"));
  if (!Array.isArray(parsed)) {
    throw new Error("icons.json musi być tablicą wpisów.");
  }
  return parsed as CatalogEntry[];
}

function checkEntry(entry: CatalogEntry): void {
  if (!NAME_PATTERN.test(entry.name)) {
    throw new Error(`Nazwa ikony „${entry.name}” nie jest zapisana małymi literami z myślnikami.`);
  }
  for (const field of ["category", "description", "origin"] as const) {
    if (entry[field].trim() === "") {
      throw new Error(`Ikona ${entry.name} nie ma pola ${field}.`);
    }
  }
}

function checkUnique(entries: readonly CatalogEntry[]): void {
  const names = new Set<string>();
  const aliases = new Set<string>();
  for (const entry of entries) {
    if (names.has(entry.name)) {
      throw new Error(`Nazwa ikony ${entry.name} występuje w icons.json więcej niż raz.`);
    }
    names.add(entry.name);
    for (const alias of entry.aliases ?? []) {
      if (aliases.has(alias)) {
        throw new Error(`Alias ${alias} występuje w icons.json więcej niż raz.`);
      }
      aliases.add(alias);
    }
  }
}

function checkFiles(entries: readonly CatalogEntry[], files: readonly string[]): void {
  const listed = new Set(entries.map((entry) => `${entry.name}.svg`));
  for (const file of files) {
    if (!listed.has(file)) {
      throw new Error(`Plik svg/${file} nie ma wpisu w icons.json.`);
    }
  }
  const present = new Set(files);
  for (const file of listed) {
    if (!present.has(file)) {
      throw new Error(`Wpis ${file.replace(".svg", "")} nie ma pliku svg/${file}.`);
    }
  }
}

export function loadCatalog(packageDir: string): CatalogIcon[] {
  const entries = readEntries(packageDir);
  entries.forEach(checkEntry);
  checkUnique(entries);
  const svgDir = join(packageDir, "svg");
  checkFiles(
    entries,
    readdirSync(svgDir).filter((file) => file.endsWith(".svg")),
  );
  return [...entries]
    .sort((left, right) => left.name.localeCompare(right.name, "en"))
    .map((entry) => {
      const parsed = parseSvg(readFileSync(join(svgDir, `${entry.name}.svg`), "utf8"));
      if (parsed.viewBox !== EXPECTED_VIEW_BOX) {
        throw new Error(`Ikona ${entry.name} ma viewBox „${parsed.viewBox}” zamiast „0 0 24 24”.`);
      }
      return { entry, nodes: parsed.nodes };
    });
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
