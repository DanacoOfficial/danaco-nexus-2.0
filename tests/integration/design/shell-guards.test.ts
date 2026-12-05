// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/integration/design/shell-guards.test.ts
// Responsibility:   Implements shell-guards.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import ts from "typescript";
import { describe, expect, it } from "vitest";

const root = fileURLToPath(new URL("../../..", import.meta.url));

function walk(dir: string, extensions: readonly string[]): string[] {
  return readdirSync(dir).flatMap((name) => {
    if (name === "node_modules" || name === "dist" || name === "coverage") return [];
    const path = join(dir, name);
    if (statSync(path).isDirectory()) return walk(path, extensions);
    return extensions.some((extension) => path.endsWith(extension)) ? [path] : [];
  });
}

const shellSources = walk(join(root, "packages/design-shell/src"), [".ts", ".tsx", ".js"]);

function offenders(files: readonly string[], pattern: RegExp): string[] {
  return files.filter((file) => pattern.test(readFileSync(file, "utf8")));
}

function withoutComments(source: string): string {
  return source.replace(/\/\*[\s\S]*?\*\//gu, "").replace(/(^|\s)\/\/.*$/gmu, "$1");
}

describe("granice powłoki (architektura design, rozdział „Bezpieczeństwo i limity”)", () => {
  it("kod powłoki nie dotyka tokenów: brak Authorization, access_token, getAccessToken i userinfo", () => {
    expect(offenders(shellSources, /Authorization|access_token|getAccessToken|userinfo/u)).toEqual(
      [],
    );
  });

  it("trasy powłoki mają prefiks aplikacji: brak adresów /api/v1/shell/", () => {
    expect(offenders(shellSources, /["'`]\/api\/v1\/(shell|auth)/u)).toEqual([]);
  });

  it("w pakietach nie ma wartości trial_not_allowed", () => {
    const files = walk(join(root, "packages"), [".ts", ".tsx", ".js", ".json"]).filter(
      (file) => !file.endsWith("package-lock.json"),
    );
    expect(offenders(files, /trial_not_allowed/u)).toEqual([]);
  });

  it("powłoka nie zależy od pakietów agenta i nie importuje kodu agenta", () => {
    const manifest = JSON.parse(
      readFileSync(join(root, "packages/design-shell/package.json"), "utf8"),
    ) as Record<string, Record<string, string> | undefined>;
    const names = [
      "dependencies",
      "devDependencies",
      "peerDependencies",
      "optionalDependencies",
    ].flatMap((key) => Object.keys(manifest[key] ?? {}));
    expect(names.filter((name) => /^@nexus\/agent|anthropic|openai/u.test(name))).toEqual([]);
    expect(offenders(shellSources, /from ["'][^"']*agent[^"']*["']/u)).toEqual([]);
  });

  it("nazwy pakietów w kodzie mają zakres @nexus i przedrostek design-", () => {
    const files = walk(join(root, "packages/design-shell"), [".ts", ".tsx", ".json"]).filter(
      (file) => !file.includes("/node_modules/"),
    );
    expect(offenders(files, /@nexus\/nexus-|from ["']nexus-shell/u)).toEqual([]);
  });

  it("teksty widoczne dla użytkownika leżą wyłącznie w słowniku messages/pl.ts", () => {
    const polish = /["'`][^"'`\n]*[ąćęłńóśźżĄĆĘŁŃÓŚŹŻ][^"'`\n]*["'`]/u;
    const files = shellSources.filter((file) => !file.endsWith("messages/pl.ts"));
    const found = files.filter((file) => polish.test(withoutComments(readFileSync(file, "utf8"))));
    expect(found).toEqual([]);
  });

  it("pliki kodu powłoki mają do 400 linii, a testy do 600 (załącznik „Układ repozytorium i struktura kodu” architektury Nexus)", () => {
    const tooLong = walk(join(root, "packages/design-shell"), [".ts", ".tsx"])
      .filter((file) => {
        const lines = readFileSync(file, "utf8").split("\n").length - 1;
        return lines > (file.includes("/tests/") ? 600 : 400);
      })
      .map((file) => file.replace(root, ""));
    expect(tooLong).toEqual([]);
  });

  it("funkcje w kodzie powłoki mają do 60 linii (załącznik „Układ repozytorium i struktura kodu” architektury Nexus)", () => {
    const tooLong: string[] = [];
    for (const file of shellSources.filter((path) => /\.tsx?$/u.test(path))) {
      const source = ts.createSourceFile(
        file,
        readFileSync(file, "utf8"),
        ts.ScriptTarget.Latest,
        true,
      );
      const visit = (node: ts.Node): void => {
        const isFunction =
          ts.isFunctionDeclaration(node) ||
          ts.isMethodDeclaration(node) ||
          ts.isArrowFunction(node) ||
          ts.isFunctionExpression(node);
        if (isFunction) {
          const first = source.getLineAndCharacterOfPosition(node.getStart()).line;
          const last = source.getLineAndCharacterOfPosition(node.getEnd()).line;
          if (last - first + 1 > 60) tooLong.push(`${file.replace(root, "")}:${String(first + 1)}`);
        }
        ts.forEachChild(node, visit);
      };
      visit(source);
    }
    expect(tooLong).toEqual([]);
  });

  it("skrypt theme-boot.js jest plikiem zewnętrznym bez eval i bez adresów sieciowych", () => {
    const text = readFileSync(join(root, "packages/design-shell/src/theme-boot.js"), "utf8");
    const source = text.replace(/^(?:\/\/[^\n]*\n)+/u, "");
    expect(source).not.toMatch(/eval\(|new Function|fetch\(|XMLHttpRequest|https?:\/\//u);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
