// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/test/slot-spec.test.ts
// Responsibility:   Implements slot-spec.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { actionUrl, findVisibleExtension, premiumOfferUrl, resolveSlotMode, serviceOrigins } from "../src/testing/index.js";
import { exampleDeclarations, exampleScenarios } from "./slot-scenarios.js";

const scenarios = exampleScenarios();

describe("specyfikacja trybu slotu", () => {
  it("scenariusze obejmują oba zachowania Free i wszystkie punkty z plików wzorcowych", () => {
    const behaviors = new Set(scenarios.map((scenario) => scenario.declaration.free_behavior));
    expect([...behaviors].sort()).toEqual(["hidden", "teaser"]);
    expect(scenarios).toHaveLength(exampleDeclarations().length);
  });

  it("tryb wynika z planu, usługi i deklaracji", () => {
    for (const { declaration, contexts } of scenarios) {
      expect(resolveSlotMode(declaration, contexts.premium)).toBe("active");
      const fallback = declaration.free_behavior;
      for (const key of ["free", "premiumWithoutService", "freeWithExtension", "premiumWithExtensionOnly"] as const) {
        expect(resolveSlotMode(declaration, contexts[key])).toBe(fallback);
      }
    }
  });

  it("adres działania i usługi Premium wynikają z context.apps", () => {
    const { declaration, contexts } = scenarios.find((scenario) => scenario.declaration.premium_provider === "agent")!;
    const extension = findVisibleExtension(declaration.id, contexts.premium)!;
    expect(actionUrl(contexts.premium, extension)).toBe("https://agent.danaco-nexus.pl/api/agent/v1/actions");
    expect(serviceOrigins(contexts.premium)).toContain("https://agent.danaco-nexus.pl");
  });

  it("adres oferty zastępuje parametr from i zachowuje resztę adresu", () => {
    const { contexts, declaration } = scenarios[0]!;
    const offer = new URL(premiumOfferUrl(contexts.free, declaration.id));
    expect(offer.pathname).toBe("/premium");
    expect(offer.searchParams.getAll("from")).toEqual([declaration.id]);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
