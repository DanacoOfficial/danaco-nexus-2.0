// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/problems.test.ts
// Responsibility:   Implements problems.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
// @vitest-environment happy-dom
import { describe, expect, it, vi } from "vitest";
import {
  bannerPropsFromProblem,
  isBannerProblem,
  planName,
  problemSlug,
  PROBLEM_EVENT,
  reportProblem,
} from "../src/core/problems.ts";
import { freeContext, jsonResponse, premiumContext } from "./support/fixtures.ts";

const REASONS = [
  ["plan_without_ai", "Agent Nexus jest w planach z Agentem Nexus.", "Zobacz plany"],
  [
    "account_unverified",
    "Potwierdź adres e-mail, aby korzystać z tej funkcji.",
    "Potwierdź adres e-mail",
  ],
  ["account_trial", "Konto próbne nie obejmuje tej funkcji.", "Załóż bezpłatne konto"],
  ["subscription_ended", "Twój plan wygasł. Twoje dane są zachowane.", "Wznów plan"],
  ["plan_not_business", "Agent Nexus jest w planie Business.", "Przejdź na Business"],
  ["wartosc_nieznana", "Agent Nexus jest w planach z Agentem Nexus.", "Zobacz plany"],
] as const;

describe("bannerPropsFromProblem: premium-required", () => {
  it.each(REASONS)(
    "reason %s daje tytuł i przycisk z tabeli „Teksty banera według `reason`” architektury design",
    (reason, title, action) => {
      const props = bannerPropsFromProblem(
        {
          type: "https://danaco-nexus.pl/problems/premium-required",
          status: 402,
          service: "agent",
          reason,
          upgrade_url: "https://home.danaco-nexus.pl/premium?from=mail",
        },
        premiumContext(),
      );
      expect(props).toMatchObject({
        kind: "premium-required",
        title,
        actionLabel: action,
        actionUrl: "https://home.danaco-nexus.pl/premium?from=mail",
      });
    },
  );

  it("bez reason zachowuje się jak plan_without_ai, a bez upgrade_url używa links.premium", () => {
    const props = bannerPropsFromProblem(
      { type: "premium-required", service: "ai" },
      freeContext(),
    );
    expect(props?.title).toBe("Nexus AI jest w planach z Agentem Nexus.");
    expect(props?.actionUrl).toBe("https://home.danaco-nexus.pl/premium?from=shell");
  });

  it("nazwę usługi bierze z rejestru, a bez kontekstu ze słownika", () => {
    const withoutContext = bannerPropsFromProblem({ type: "premium-required", service: "memory" });
    expect(withoutContext?.title).toContain("Nexus Memory");
    expect(withoutContext?.actionUrl).toBeNull();
    const unknown = bannerPropsFromProblem({ type: "premium-required", service: "nieznana" });
    expect(unknown?.title).toContain("nieznana");
    expect(bannerPropsFromProblem({ type: "premium-required" })?.title).toContain("wyższy plan");
  });

  it("pokazuje detail problemu jako opis i odrzuca niebezpieczny upgrade_url", () => {
    const props = bannerPropsFromProblem(
      {
        type: "premium-required",
        service: "agent",
        detail: "Opis",
        upgrade_url: "javascript:alert(1)",
      },
      freeContext(),
    );
    expect(props?.detail).toBe("Opis");
    expect(props?.actionUrl).toBe("https://home.danaco-nexus.pl/premium?from=shell");
  });
});

describe("bannerPropsFromProblem: plan-limit-exceeded", () => {
  it("pokazuje detail jako tytuł, zużycie i propozycję planu z upgrade_to", () => {
    const props = bannerPropsFromProblem(
      {
        type: "plan-limit-exceeded",
        status: 429,
        detail: "Wykorzystano limit skrzynek.",
        used: 3,
        limit: 3,
        unit: "skrzynek",
        plan: "free",
      },
      freeContext(),
    );
    expect(props).toMatchObject({
      kind: "plan-limit",
      title: "Wykorzystano limit skrzynek.",
      actionLabel: "Przejdź na Standard",
      usage: { used: 3, limit: 3, unit: "skrzynek", label: "Wykorzystano 3 z 3 skrzynek" },
    });
  });

  it("dla planu premium bez upgrade_to proponuje przegląd planów i obsługuje brak jednostki", () => {
    const props = bannerPropsFromProblem(
      { type: "plan-limit-exceeded", used: 5, limit: 10, plan: "premium" },
      premiumContext(),
    );
    expect(props?.title).toBe("Przekroczono limit planu.");
    expect(props?.actionLabel).toBe("Zobacz plany");
    expect(props?.usage?.label).toBe("Wykorzystano 5 z 10");
    expect(bannerPropsFromProblem({ type: "plan-limit-exceeded", used: 1, limit: 0 })?.usage).toBeNull();
  });
});

describe("pomocnicze funkcje problemów", () => {
  it("wylicza końcowy segment typu i zna nazwy planów", () => {
    expect(problemSlug("https://danaco-nexus.pl/problems/plan-limit-exceeded")).toBe("plan-limit-exceeded");
    expect(problemSlug("plan-limit-exceeded")).toBe("plan-limit-exceeded");
    expect(planName("professional")).toBe("Professional");
    expect(planName("zespol")).toBe("Zespol");
    expect(planName(null)).toBe("wyższy plan");
  });

  it("zwraca null dla problemów bez banera", () => {
    expect(bannerPropsFromProblem({ type: "not-found" })).toBeNull();
    expect(isBannerProblem({ type: "not-found" })).toBe(false);
    expect(isBannerProblem({ type: "plan-limit-exceeded" })).toBe(true);
  });

  it("reportProblem publikuje zdarzenie z problemem z obiektu i z odpowiedzi HTTP", async () => {
    const listener = vi.fn();
    window.addEventListener(PROBLEM_EVENT, listener);
    await reportProblem({ type: "premium-required" });
    const response = jsonResponse({ type: "plan-limit-exceeded" }, 429);
    const problem = await reportProblem(response);
    expect(problem).toMatchObject({ type: "plan-limit-exceeded", status: 429 });
    expect(listener).toHaveBeenCalledTimes(2);
    expect(await reportProblem(new Response("nie json", { status: 500 }))).toBeNull();
    expect(listener).toHaveBeenCalledTimes(2);
    window.removeEventListener(PROBLEM_EVENT, listener);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
