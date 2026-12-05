// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/testing/slot-checks.ts
// Responsibility:   Implements slot-checks.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { SlotHarness, SlotScenario } from "./harness.js";
import type { SlotCheck } from "./check-support.js";
import { activeChecks } from "./slot-checks-active.js";
import { hiddenChecks } from "./slot-checks-hidden.js";
import { teaserChecks } from "./slot-checks-teaser.js";

export const slotChecks: SlotCheck[] = [...hiddenChecks, ...teaserChecks, ...activeChecks];

export function checksFor(scenario: SlotScenario): SlotCheck[] {
  return slotChecks.filter((check) => check.applies(scenario));
}

/** Uruchamia wszystkie sprawdzenia scenariusza i zwraca opisy naruszeń (pusta lista oznacza zgodność). */
export async function collectViolations(harness: SlotHarness, scenario: SlotScenario): Promise<string[]> {
  const violations: string[] = [];
  for (const check of checksFor(scenario)) {
    try {
      await check.run(harness, scenario);
    } catch (error) {
      violations.push(`${check.name}: ${error instanceof Error ? error.message : String(error)}`);
    }
  }
  return violations;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
