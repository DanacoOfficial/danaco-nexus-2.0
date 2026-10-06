import { describe, expect, it } from "vitest";
import { isPlanLimitProblem, isPremiumRequiredProblem } from "../src/index.ts";
import { PLAN_LIMIT_TYPE, PREMIUM_REQUIRED_TYPE } from "../src/index.ts";

describe("strażnicy typów problemów", () => {
  it("rozpoznają wymagany-premium", () => {
    const problem = { type: PREMIUM_REQUIRED_TYPE, service: "agent", upgrade_url: "/premium" };
    expect(isPremiumRequiredProblem(problem)).toBe(true);
    expect(isPlanLimitProblem(problem)).toBe(false);
  });

  it("rozpoznają limit-planu", () => {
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
