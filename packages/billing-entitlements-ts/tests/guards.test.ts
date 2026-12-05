// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-entitlements-ts/tests/guards.test.ts
// Responsibility:   Implements guards.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { isPlanLimitProblem, isPremiumRequiredProblem } from "../src/index.ts";
import { PLAN_LIMIT_TYPE, PREMIUM_REQUIRED_TYPE } from "../src/index.ts";

describe("strażnicy typów problemów", () => {
  it("rozpoznają premium-required", () => {
    const problem = { type: PREMIUM_REQUIRED_TYPE, service: "agent", upgrade_url: "/premium" };
    expect(isPremiumRequiredProblem(problem)).toBe(true);
    expect(isPlanLimitProblem(problem)).toBe(false);
  });

  it("rozpoznają plan-limit-exceeded", () => {
    const problem = {
      type: PLAN_LIMIT_TYPE,
      limit: 10,
      used: 4,
      unit: "B",
      upgrade_url: "/premium",
    };
    expect(isPlanLimitProblem(problem)).toBe(true);
    expect(isPremiumRequiredProblem(problem)).toBe(false);
  });

  it("odrzucają wartości niebędące problemami", () => {
    for (const value of [null, undefined, "tekst", 5, {}, { type: PLAN_LIMIT_TYPE }]) {
      expect(isPremiumRequiredProblem(value)).toBe(false);
      expect(isPlanLimitProblem(value)).toBe(false);
    }
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
