// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/nexus-ai-parity.test.ts
// Responsibility:   Implements nexus-ai-parity.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import type { Theme } from "../src/index.ts";
import { resolveVariable, variablesOf } from "./support/css-variables.ts";
import { tokenSet, valuesByVariable } from "./support/token-set.ts";

const LEGACY_CSS = readFileSync(
  join(import.meta.dirname, "fixtures", "nexus-ai-tokens.css"),
  "utf8",
);

/** Stała wymienia zmiany nazw z tabeli „Konflikty wartości tokenów i rozstrzygnięcia” w design.md (cienie, efekty,
/** warstwy). */
const RENAMED: Readonly<Record<string, string>> = {
  "--shadow-soft": "--nx-elevation-flat",
  "--shadow-medium": "--nx-elevation-raised",
  "--shadow-floating": "--nx-elevation-floating",
  "--shadow-hard": "--nx-effect-hard",
  "--shadow-glass": "--nx-effect-glass",
  "--shadow-glow-ai": "--nx-effect-glow-premium",
  "--z-scrim": "--nx-z-overlay",
  "--z-dialog": "--nx-z-modal",
};

/** Warstwy przejęte ze skali Nexus One: różnią się wartością (tabela „Konflikty wartości tokenów i rozstrzygnięcia”, wiersz „Warstwy”). */
const CHANGED_VALUES = ["--z-drop-overlay", "--z-popover", "--z-toast", "--z-tooltip"];

function newName(legacy: string): string {
  return RENAMED[legacy] ?? `--nx-${legacy.slice(2)}`;
}

function legacyValues(theme: Extract<Theme, "light" | "dark">): Map<string, string> {
  const base = variablesOf(LEGACY_CSS, ":root");
  const themed = theme === "light" ? new Map<string, string>() : variablesOf(LEGACY_CSS, ".dark");
  const merged = new Map([...base, ...themed]);
  return new Map([...merged.keys()].map((name) => [name, resolveVariable(name, merged)]));
}

describe.each(["light", "dark"] as const)(
  "zgodność z nexus-ai/design-tokens/dist/tokens.css, motyw %s",
  (theme) => {
    it("każda zmienna Nexus AI ma odpowiednik z tą samą rozwiązaną wartością poza zmianami z tabeli „Konflikty wartości tokenów i rozstrzygnięcia”", async () => {
      const set = await tokenSet();
      const current = valuesByVariable([...set.core, ...set.themes[theme]]);
      const missing: string[] = [];
      const different: string[] = [];
      for (const [name, value] of legacyValues(theme)) {
        const actual = current.get(newName(name));
        if (actual === undefined) missing.push(name);
        else if (actual !== value) different.push(name);
      }
      expect(missing).toEqual([]);
      expect(different.sort()).toEqual(CHANGED_VALUES);
    });
  },
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
