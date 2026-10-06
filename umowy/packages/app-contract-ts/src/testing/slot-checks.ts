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
