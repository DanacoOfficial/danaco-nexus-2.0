// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tools/design-codemods/tests/files.test.ts
// Responsibility:   Implements files.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { mkdir, mkdtemp, readFile, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { run } from "../src/cli.ts";
import { collectFiles, transformFiles } from "../src/files.ts";
import { renameThemeClass } from "../src/theme-class.ts";

let root = "";

beforeEach(async () => {
  root = await mkdtemp(join(tmpdir(), "codemods-"));
  await mkdir(join(root, "src"));
  await mkdir(join(root, "node_modules"));
  await writeFile(join(root, "src", "app.css"), ".dark a { color: red }\n");
  await writeFile(join(root, "src", "theme.ts"), 'root.classList.add("dark");\n');
  await writeFile(join(root, "src", "notes.txt"), ".dark\n");
  await writeFile(join(root, "node_modules", "lib.css"), ".dark a {}\n");
});

afterEach(async () => {
  await rm(root, { recursive: true, force: true });
});

describe("collectFiles", () => {
  it("zbiera pliki źródłowe, pomijając zależności i inne rozszerzenia", async () => {
    const files = (await collectFiles(root)).map((path) => path.slice(root.length + 1)).sort();
    expect(files).toEqual([join("src", "app.css"), join("src", "theme.ts")]);
  });

  it("zwraca pojedynczy plik bez filtrowania rozszerzeń", async () => {
    const path = join(root, "src", "notes.txt");
    expect(await collectFiles(path)).toEqual([path]);
  });
});

describe("transformFiles", () => {
  it("zapisuje zmiany i raportuje liczbę zamian", async () => {
    const reports = await transformFiles([root], renameThemeClass, {
      declarations: false,
      write: true,
    });
    expect(reports.map((report) => report.changes)).toEqual([1, 1]);
    expect(await readFile(join(root, "src", "app.css"), "utf8")).toBe(
      '[data-theme="dark"] a { color: red }\n',
    );
  });

  it("w próbie bez zapisu nie zmienia plików", async () => {
    const reports = await transformFiles([root], renameThemeClass, {
      declarations: false,
      write: false,
    });
    expect(reports).toHaveLength(2);
    expect(await readFile(join(root, "src", "app.css"), "utf8")).toBe(".dark a { color: red }\n");
  });

  it("raportuje pliki z samymi uwagami", async () => {
    await writeFile(join(root, "src", "check.ts"), 'if (root.classList.contains("dark")) {}\n');
    const reports = await transformFiles([join(root, "src", "check.ts")], renameThemeClass, {
      declarations: false,
      write: true,
    });
    expect(reports).toHaveLength(1);
    expect(reports[0]?.changes).toBe(0);
    expect(reports[0]?.warnings).toHaveLength(1);
  });
});

describe("run", () => {
  it("zwraca 2 bez argumentów, dla nieznanego codemodu i bez ścieżek", async () => {
    const stderr = process.stderr.write.bind(process.stderr);
    process.stderr.write = () => true;
    try {
      expect(await run([])).toBe(2);
      expect(await run(["nieznany", root])).toBe(2);
      expect(await run(["constructor", root])).toBe(2);
      expect(await run(["theme-class"])).toBe(2);
    } finally {
      process.stderr.write = stderr;
    }
  });

  it("wykonuje codemod i wypisuje raport", async () => {
    const lines: string[] = [];
    const stdout = process.stdout.write.bind(process.stdout);
    process.stdout.write = (chunk: string) => {
      lines.push(chunk);
      return true;
    };
    try {
      expect(await run(["theme-class", "--dry-run", root])).toBe(0);
    } finally {
      process.stdout.write = stdout;
    }
    expect(lines.join("")).toContain("Razem 2 zmian w 2 plikach");
    expect(await readFile(join(root, "src", "app.css"), "utf8")).toBe(".dark a { color: red }\n");
  });

  it("przekazuje opcję --declarations", async () => {
    await writeFile(join(root, "src", "vars.css"), "a { --accent: 1; color: var(--accent) }\n");
    const stdout = process.stdout.write.bind(process.stdout);
    process.stdout.write = () => true;
    try {
      await run(["nexus-ai-vars", "--declarations", join(root, "src", "vars.css")]);
    } finally {
      process.stdout.write = stdout;
    }
    expect(await readFile(join(root, "src", "vars.css"), "utf8")).toBe(
      "a { --nx-accent: 1; color: var(--nx-accent) }\n",
    );
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
