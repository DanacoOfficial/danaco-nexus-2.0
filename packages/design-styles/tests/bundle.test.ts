// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-styles/tests/bundle.test.ts
// Responsibility:   Implements bundle.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { cpSync, mkdtempSync, readFileSync, readdirSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, describe, expect, it } from "vitest";
import {
  readCssSources,
  renderComponentCssModule,
  writeComponentCssModule,
  writeCssFiles,
} from "../src/generator/component-css.ts";
import { bundleCss, componentCss, componentStyleNames, createStyleSheet } from "../src/index.ts";

const PACKAGE_DIR = join(import.meta.dirname, "..");
const created: string[] = [];

const isCssSource = (path: string) => !path.endsWith(".ts");

afterEach(() => {
  for (const dir of created.splice(0)) rmSync(dir, { recursive: true });
});

describe("moduł generowany", () => {
  it("jest zgodny z plikami src/*.css (polecenie generate)", () => {
    const sources = readCssSources(join(PACKAGE_DIR, "src"));
    expect(readFileSync(join(PACKAGE_DIR, "src", "generated", "component-css.ts"), "utf8")).toBe(
      renderComponentCssModule(sources),
    );
  });

  it("zaczyna od reguł wspólnych i ruchu, a resztę układa alfabetycznie", () => {
    expect(componentStyleNames.slice(0, 2)).toEqual(["base", "motion"]);
    const rest = componentStyleNames.slice(2);
    expect(rest).toEqual([...rest].sort());
  });

  it("zapisuje moduł i pliki CSS w podanym katalogu", () => {
    const dir = mkdtempSync(join(tmpdir(), "design-styles-"));
    created.push(dir);
    cpSync(join(PACKAGE_DIR, "src"), join(dir, "src"), { recursive: true, filter: isCssSource });
    expect(readFileSync(writeComponentCssModule(dir), "utf8")).toContain('"button"');
    const written = writeCssFiles(dir);
    expect(readdirSync(join(dir, "dist"))).toContain("styles.css");
    expect(written).toHaveLength(componentStyleNames.length + 1);
    expect(readFileSync(join(dir, "dist", "styles.css"), "utf8")).toBe(bundleCss());
  });
});

describe("interfejs pakietu", () => {
  it("skleja wszystkie arkusze albo wskazane", () => {
    expect(bundleCss(["button"])).toBe(componentCss.button);
    expect(bundleCss()).toContain(".nx-dialog");
  });

  it("tworzy arkusz konstruowalny z treścią komponentów", () => {
    const sheet = createStyleSheet(["base"]);
    expect(sheet.cssRules.length).toBeGreaterThan(0);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
