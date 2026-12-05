// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-tokens/tests/compat-values.test.ts
// Responsibility:   Implements compat-values.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import type { Theme } from "../src/index.ts";
import { colorDifference } from "./support/color-difference.ts";
import { compatLayer, readFixture } from "./support/compat.ts";
import { resolveVariable, variablesOf } from "./support/css-variables.ts";
import { tokenSet, valuesByVariable } from "./support/token-set.ts";

type Tolerances = readonly (readonly [RegExp, number])[];

/** Stała określa największą dopuszczoną różnicę ΔE (CIE76) między starym kolorem a jego aliasem, według grup nazw. */
const COLOR_TOLERANCE: Tolerances = [
  [/^--nm-color-brand-/, 0.5],
  [/^--nm-color-violet-/, 9],
  [/^--nm-color-neutral-/, 8],
  [/^--nm-color-(red|green|amber)-/, 26],
  [/^--nm-theme-/, 30],
];

/** Stała określa największą dopuszczoną różnicę wymiaru (px lub ms) między starą wartością a aliasem. */
const DIMENSION_TOLERANCE: Tolerances = [
  [/^--nm-space-/, 0],
  [/^--nm-font-size-/, 3],
  [/^--nm-radius-/, 2],
  [/^--nm-motion-duration-/, 60],
];

const IDENTICAL = /^--nm-(font-weight-|motion-easing-(standard|enter|exit)$)/;

/**
 * Poza porównaniem: wygaszony motyw midnight, krój pisma (Inter zamiast Figtree), pełne zaokrąglenie
 * (`pill` ma inną wartość) i krzywa emphasized (rozstrzygnięcie z rozdziału „Konflikty wartości tokenów i rozstrzygnięcia” architektury design: wygrywa Nexus AI).
 */
const NOT_COMPARED = /^--nm-(color-midnight-|font-family-|radius-full|motion-easing-emphasized)/;

/** Role ciemnych motywów Nexus Mail łączą ciemny tekst z jasnym wypełnieniem; Nexus AI odwrotnie. */
const ROLES_COMPARED_IN = "light";

const LIGHT_SELECTOR = ":root, [data-theme='light']";

function toleranceFor(name: string, table: Tolerances): number | undefined {
  return table.find(([pattern]) => pattern.test(name))?.[1];
}

function mailValues(theme: Theme): Map<string, string> {
  const css = readFixture("nexus-mail-tokens.css");
  const base = variablesOf(css, LIGHT_SELECTOR);
  const themed =
    theme === "light" ? new Map<string, string>() : variablesOf(css, `[data-theme='${theme}']`);
  const merged = new Map([...base, ...themed]);
  return new Map([...merged.keys()].map((name) => [name, resolveVariable(name, merged)]));
}

function deviation(name: string, legacy: string, actual: string): { value: number; limit: number } {
  const colorLimit = toleranceFor(name, COLOR_TOLERANCE);
  if (colorLimit !== undefined)
    return { value: colorDifference(legacy, actual), limit: colorLimit };
  const dimensionLimit = toleranceFor(name, DIMENSION_TOLERANCE);
  if (dimensionLimit !== undefined) {
    return {
      value: Math.abs(Number.parseFloat(legacy) - Number.parseFloat(actual)),
      limit: dimensionLimit,
    };
  }
  if (IDENTICAL.test(name)) return { value: legacy === actual ? 0 : Infinity, limit: 0 };
  throw new Error(`Brak grupy tolerancji dla ${name}`);
}

describe.each(["light", "dark", "amoled"] as const)(
  "wartości aliasów Nexus Mail, motyw %s",
  (theme) => {
    it("odchylenie od starej wartości mieści się w tolerancji grupy", async () => {
      const { aliases } = await compatLayer("nexus-mail");
      const set = await tokenSet();
      const current = valuesByVariable([...set.core, ...set.themes[theme]]);
      const violations: string[] = [];
      for (const [name, legacy] of mailValues(theme)) {
        if (NOT_COMPARED.test(name)) continue;
        if (name.startsWith("--nm-theme-") && theme !== ROLES_COMPARED_IN) continue;
        const target = aliases[name] ?? "";
        const { value, limit } = deviation(name, legacy, current.get(target) ?? "");
        if (value > limit)
          violations.push(`${name} -> ${target}: ${value.toFixed(1)} > ${String(limit)}`);
      }
      expect(violations).toEqual([]);
    });
  },
);

/** Stała wymienia warstwy przejęte ze skali Nexus One (tabela „Konflikty wartości tokenów i rozstrzygnięcia”, wiersz
/** „Warstwy”): to jedyne zmiany wartości. */
const AI_CHANGED_VALUES = ["--z-drop-overlay", "--z-popover", "--z-toast", "--z-tooltip"];

function aiValues(theme: "light" | "dark"): Map<string, string> {
  const css = readFixture("nexus-ai-tokens.css");
  const base = variablesOf(css, ":root");
  const merged = new Map([...base, ...(theme === "dark" ? variablesOf(css, ".dark") : [])]);
  return new Map([...merged.keys()].map((name) => [name, resolveVariable(name, merged)]));
}

describe.each(["light", "dark"] as const)("wartości aliasów Nexus AI, motyw %s", (theme) => {
  it("alias daje starą wartość poza zmianami warstw z tabeli „Konflikty wartości tokenów i rozstrzygnięcia”", async () => {
    const { aliases } = await compatLayer("nexus-ai");
    const set = await tokenSet();
    const current = valuesByVariable([...set.core, ...set.themes[theme]]);
    const different = [...aiValues(theme)]
      .filter(([name, legacy]) => current.get(aliases[name] ?? "") !== legacy)
      .map(([name]) => name);
    expect(different.sort()).toEqual(AI_CHANGED_VALUES);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
