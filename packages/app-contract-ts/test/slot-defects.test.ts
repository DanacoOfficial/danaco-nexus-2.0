// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/test/slot-defects.test.ts
// Responsibility:   Implements slot-defects.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { collectViolations } from "../src/testing/index.js";
import { referenceHarness, type Defect } from "./reference-slot.js";
import { exampleScenarios } from "./slot-scenarios.js";

const scenarios = exampleScenarios();
const hiddenScenario = scenarios.find((scenario) => scenario.declaration.free_behavior === "hidden")!;
const teaserScenario = scenarios.find((scenario) => scenario.declaration.free_behavior === "teaser")!;

/** Naruszenie, scenariusz, który je ujawnia, i fragment nazwy sprawdzenia, które musi zgłosić. */
const cases: [Defect, typeof hiddenScenario, string][] = [
  ["hidden-leaves-wrapper", hiddenScenario, "hidden: brak węzła DOM"],
  ["viewed-on-every-mount", teaserScenario, "nie powtarzają viewed"],
  ["session-id-per-request", teaserScenario, "kliknięcie wysyła activated"],
  ["session-shared-between-tabs", teaserScenario, "nowa karta wysyła viewed z innym session_id"],
  ["teaser-without-badge", teaserScenario, "odznaką Premium"],
  ["teaser-calls-service", teaserScenario, "jedno viewed na sesję i wyłącznie własny BFF"],
  ["offer-without-from", teaserScenario, "przechodzi na ofertę z from"],
  ["no-activated-event", teaserScenario, "kliknięcie wysyła activated"],
  ["funnel-failure-blocks-navigation", teaserScenario, "błąd lejka nie blokuje przejścia"],
  ["premium-double-post", teaserScenario, "dokładnie jedno POST działania"],
  ["no-idempotency-key", teaserScenario, "dokładnie jedno POST działania"],
  ["no-invoke-event", teaserScenario, "nexus-extension-invoke"],
  ["ignores-prevent-default", teaserScenario, "anulowane nexus-extension-invoke"],
  ["trusts-extensions-for-free", hiddenScenario, "Free z wpisem extensions, hidden"],
  ["shows-without-service", hiddenScenario, "Premium z wpisem extensions bez usługi w services, hidden"],
];

describe("zestaw kontraktowy slotu wykrywa naruszenia", () => {
  it("implementacja zgodna nie ma naruszeń w żadnym scenariuszu", async () => {
    for (const scenario of scenarios) {
      expect(await collectViolations(referenceHarness(), scenario)).toEqual([]);
    }
  }, 60_000);

  it.each(cases)("%s", async (defect, scenario, expected) => {
    const violations = await collectViolations(referenceHarness([defect]), scenario);
    expect(violations.some((violation) => violation.includes(expected)), violations.join("\n")).toBe(true);
  });

  it("Free wysyłające POST /api/agent/v1/actions jest wykrywane w każdym scenariuszu z zaślepką", async () => {
    const violations = await collectViolations(referenceHarness(["teaser-calls-service"]), teaserScenario);
    expect(violations.some((violation) => violation.includes("poza własny BFF"))).toBe(true);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
