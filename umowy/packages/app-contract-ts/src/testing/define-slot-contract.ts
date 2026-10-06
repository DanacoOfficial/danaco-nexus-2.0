import { describe, it } from "vitest";
import type { SlotHarness, SlotScenario } from "./harness.js";
import { checksFor } from "./slot-checks.js";

/** Rejestruje testy kontraktowe slotu w vitest: jedna grupa na scenariusz, jeden test na sprawdzenie. */
export function defineSlotContract(harness: SlotHarness, scenarios: SlotScenario[]): void {
  describe(`kontrakt slotu: ${harness.name}`, () => {
    for (const scenario of scenarios) {
      describe(scenario.name, () => {
        for (const check of checksFor(scenario)) {
          it(check.name, () => check.run(harness, scenario));
        }
      });
    }
  });
}
