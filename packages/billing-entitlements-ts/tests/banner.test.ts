// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-entitlements-ts/tests/banner.test.ts
// Responsibility:   Implements banner.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { bannerPropsFromProblem } from "../src/index.ts";
import type { PlanLimitProblem, PremiumRequiredProblem } from "../src/index.ts";
import { PLAN_LIMIT_TYPE, PREMIUM_REQUIRED_REASONS, PREMIUM_REQUIRED_TYPE } from "../src/index.ts";

const UPGRADE_URL = "https://home.danaco-nexus.pl/premium?from=banner:mail";

function premiumProblem(overrides: Partial<PremiumRequiredProblem> = {}): PremiumRequiredProblem {
  return {
    type: PREMIUM_REQUIRED_TYPE,
    title: "Ta funkcja wymaga Nexus Premium",
    status: 402,
    service: "agent",
    reason: "plan_without_ai",
    upgrade_url: UPGRADE_URL,
    ...overrides,
  };
}

function limitProblem(overrides: Partial<PlanLimitProblem> = {}): PlanLimitProblem {
  return {
    type: PLAN_LIMIT_TYPE,
    title: "Przekroczono limit planu",
    status: 429,
    detail: "Brak miejsca na koncie. Usuń niepotrzebne pliki.",
    limit_name: "storage.bytes",
    limit: 104857600,
    used: 52101120,
    requested: 1048576,
    unit: "B",
    plan: "free",
    upgrade_url: "https://home.danaco-nexus.pl/premium?from=banner:cloud",
    ...overrides,
  };
}

describe("premium-required", () => {
  it.each(PREMIUM_REQUIRED_REASONS)("mapuje reason %s", (reason) => {
    expect(bannerPropsFromProblem(premiumProblem({ reason }))).toMatchSnapshot();
  });

  it("traktuje nieznany reason jak plan_without_ai", () => {
    const unknown = premiumProblem({ reason: "nowy_powod" as PremiumRequiredProblem["reason"] });
    expect(bannerPropsFromProblem(unknown)).toEqual(
      bannerPropsFromProblem(premiumProblem({ reason: "plan_without_ai" })),
    );
  });

  it("używa nazwy usługi z kontekstu aplikacji", () => {
    const props = bannerPropsFromProblem(premiumProblem({ service: "memory" }), {
      serviceNames: { memory: "Pamięć Nexusa" },
    });
    expect(props.title).toBe("Pamięć Nexusa jest w planach z Agentem Nexus.");
  });

  it("dla usługi spoza słownika używa nazwy ogólnej", () => {
    const props = bannerPropsFromProblem(premiumProblem({ service: "inna" }));
    expect(props.title).toBe("Ta funkcja jest w planach z Agentem Nexus.");
  });

  it("przenosi detail do opisu", () => {
    const props = bannerPropsFromProblem(premiumProblem({ detail: "Agent Nexus jest w Premium." }));
    expect(props.description).toBe("Agent Nexus jest w Premium.");
  });

  it("nie pokazuje ceny w żadnym tekście", () => {
    for (const reason of PREMIUM_REQUIRED_REASONS) {
      const props = bannerPropsFromProblem(premiumProblem({ reason }));
      expect(`${props.title} ${props.action.label}`).not.toMatch(/\d|zł|PLN/);
    }
  });
});

describe("plan-limit-exceeded", () => {
  it("mapuje limit miejsca w planie Free", () => {
    expect(bannerPropsFromProblem(limitProblem())).toMatchSnapshot();
  });

  it("mapuje limit liczbowy w planie Premium z propozycją wyższego planu", () => {
    const { detail: _detail, ...withoutDetail } = limitProblem({
      limit_name: "mail.mailboxes",
      limit: 5,
      used: 5,
      unit: "szt.",
      plan: "premium",
    });
    expect(bannerPropsFromProblem(withoutDetail)).toMatchSnapshot();
  });

  it("używa upgrade_to z odpowiedzi przed planem następnym", () => {
    const props = bannerPropsFromProblem(limitProblem({ upgrade_to: "ultra" }));
    expect(props.action.label).toBe("Przejdź na Ultra AI");
  });

  it("bez wyższego planu proponuje zmianę planu", () => {
    const props = bannerPropsFromProblem(limitProblem({ plan: "ultra", upgrade_to: null }));
    expect(props.action.label).toBe("Zmień plan");
  });

  it("formatuje bajty z przecinkiem dziesiętnym", () => {
    expect(bannerPropsFromProblem(limitProblem()).usage?.label).toBe("49,7 MB z 100 MB");
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
