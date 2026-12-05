// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/shell/fixtures.ts
// Responsibility:   Implements fixtures.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { expect, test as base, type Page } from "@playwright/test";
import { installBff, type Bff, type BffOptions } from "./bff.ts";

export type Library = "react" | "lit";
export const LIBRARIES: readonly Library[] = ["react", "lit"];

/** Skrypt zbiera zdarzenia naruszenia CSP na stronie od pierwszego skryptu. */
const CSP_COLLECTOR = `window.cspViolations = [];
document.addEventListener("securitypolicyviolation", (event) => {
  window.cspViolations.push(event.violatedDirective + " " + event.blockedURI);
});`;

interface ShellFixtures {
  errors: string[];
  open: (library: Library, options: BffOptions, query?: string) => Promise<Bff>;
}

declare global {
  interface Window {
    cspViolations?: string[];
  }
}

export const test = base.extend<ShellFixtures>({
  errors: [
    async ({ page }, use) => {
      const errors: string[] = [];
      page.on("console", (message) => {
        if (message.type() !== "error") return;
        // Przeglądarka zgłasza w konsoli każdą odpowiedź 4xx/5xx i przerwane połączenie z API; scenariusze
        // błędów celowo je wywołują, więc liczą się tylko pozostałe błędy.
        const apiResourceFailure =
          message.text().startsWith("Failed to load resource") &&
          message.location().url.includes("/api/");
        if (!apiResourceFailure) errors.push(message.text());
      });
      page.on("pageerror", (error) => {
        errors.push(error.message);
      });
      await page.addInitScript(CSP_COLLECTOR);
      await use(errors);
      expect(errors, "błędy konsoli").toEqual([]);
      expect(
        await page.evaluate(() => window.cspViolations ?? []).catch(() => []),
        "naruszenia CSP",
      ).toEqual([]);
    },
    { auto: true },
  ],
  open: async ({ page }, use) => {
    await use(async (library, options, query = "") => {
      const bff = await installBff(page, options);
      await page.goto(`/shell-${library}.html?app=${options.app}${query}`);
      return bff;
    });
  },
});

export { expect };

export function shellOf(page: Page) {
  return page.locator(".nx-shell");
}

/** Czeka, aż pasek zakończy pobieranie kontekstu. */
export async function waitReady(page: Page): Promise<void> {
  await expect(shellOf(page)).toHaveAttribute("data-status", "ready");
}

export async function recordedEvents(page: Page): Promise<{ type: string; detail: unknown }[]> {
  return page.evaluate(() => window.shellEvents ?? []);
}

declare global {
  interface Window {
    shellEvents?: { type: string; detail: unknown }[];
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
