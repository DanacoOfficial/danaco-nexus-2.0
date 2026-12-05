// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/shell/actions.ts
// Responsibility:   Implements actions.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Page } from "@playwright/test";
import { expect } from "./fixtures.ts";

export async function openAccountMenu(page: Page): Promise<void> {
  await page.getByRole("button", { name: /^Konto:/u }).click();
  await expect(page.getByRole("menu", { name: "Konto" })).toBeVisible();
}

export async function chooseTheme(
  page: Page,
  name: "Zgodny z systemem" | "Jasny" | "Ciemny",
): Promise<void> {
  await openAccountMenu(page);
  await page.getByRole("menuitemradio", { name }).click();
}

export async function openSwitcher(page: Page): Promise<void> {
  await page.getByRole("button", { name: "Aplikacje Nexus" }).click();
  await expect(page.getByRole("dialog", { name: "Aplikacje Nexus" })).toBeVisible();
}

/** Liczba węzłów punktu Agenta w pasku; w Free ma być zero. */
export function agentNodes(page: Page): Promise<number> {
  return page.evaluate(
    () => document.querySelectorAll('[data-point="shell.bar.agent"], [slot=agent]').length,
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
