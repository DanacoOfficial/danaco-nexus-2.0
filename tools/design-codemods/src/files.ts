// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/design-codemods/src/files.ts
// Responsibility:   Implements files.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readdir, readFile, stat, writeFile } from "node:fs/promises";
import { extname, join } from "node:path";
import type { Transform, TransformContext } from "./types.ts";

export const SOURCE_EXTENSIONS: readonly string[] = [
  ".css",
  ".scss",
  ".pcss",
  ".html",
  ".ts",
  ".tsx",
  ".js",
  ".jsx",
  ".mjs",
  ".vue",
  ".svelte",
];

const SKIPPED_DIRECTORIES = new Set(["node_modules", "dist", "build", "coverage", ".git"]);

export interface FileReport {
  readonly path: string;
  readonly changes: number;
  readonly warnings: readonly string[];
}

/** Funkcja zwraca pliki źródłowe pod ścieżką (plik albo katalog), bez katalogów zależności i wyników budowy. */
export async function collectFiles(path: string): Promise<string[]> {
  if (!(await stat(path)).isDirectory()) return [path];
  const files: string[] = [];
  for (const entry of await readdir(path, { withFileTypes: true })) {
    if (SKIPPED_DIRECTORIES.has(entry.name)) continue;
    const child = join(path, entry.name);
    if (entry.isDirectory()) files.push(...(await collectFiles(child)));
    else if (SOURCE_EXTENSIONS.includes(extname(entry.name).toLowerCase())) files.push(child);
  }
  return files;
}

/** Przekształca pliki; zapisuje zmiany, chyba że `write` jest fałszem (próba bez zapisu). */
export async function transformFiles(
  paths: readonly string[],
  transform: Transform,
  options: { readonly declarations: boolean; readonly write: boolean },
): Promise<FileReport[]> {
  const reports: FileReport[] = [];
  for (const root of paths) {
    for (const path of await collectFiles(root)) {
      const context: TransformContext = {
        declarations: options.declarations,
        extension: extname(path).toLowerCase(),
      };
      const result = transform(await readFile(path, "utf8"), context);
      if (result.changes > 0 && options.write) await writeFile(path, result.output);
      if (result.changes > 0 || result.warnings.length > 0) {
        reports.push({ path, changes: result.changes, warnings: result.warnings });
      }
    }
  }
  return reports;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
