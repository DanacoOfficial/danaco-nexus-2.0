// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/src/testing/define-slot-contract.ts
// Responsibility:   Implements define-slot-contract.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
