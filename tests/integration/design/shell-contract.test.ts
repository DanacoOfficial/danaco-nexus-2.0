// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           tests/integration/design/shell-contract.test.ts
// Responsibility:   Implements shell-contract.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import {
  contextErrors,
  fixtureNames,
  premiumFileErrors,
  problemBody,
  readFixture,
} from "../../../apps/design-gallery/tests/shell/contracts.ts";

/** Przykład z architektury design, rozdział „Powłoka nawigacji — kontrakt”: powłoka w Nexus Mail, konto z planem Personal Premium. */
const EXAMPLE_FROM_ARCHITECTURE = {
  context_version: 1,
  user: {
    name: "Anna Nowak",
    email: "anna@nexus.mail.pl",
    email_verified: true,
    initials: "AN",
    picture_url: "/api/mail/v1/shell/avatar",
  },
  plan: "premium",
  active: true,
  tier: "premium",
  paid_state: "active",
  upgrade_to: "professional",
  org_id: null,
  services: ["agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"],
  registry_version: "20261103-101500-1a2b3c4d",
  apps: [
    {
      id: "home",
      product_name: "Nexus Home",
      kind: "home",
      category: "Tożsamość",
      summary: "Konto, profil i ustawienia",
      url: "https://home.danaco-nexus.pl/",
      icon: "app-home",
      plan: "free",
      order: 0,
      status: "available",
      state: "available",
      maintenance_message: null,
      position: 0,
      pinned: true,
    },
  ],
  extensions: [
    {
      id: "agent.mail.summarize",
      point: "mail.message.actions",
      service: "agent",
      label: "Podsumuj",
      icon: "action-summarize",
      action: { method: "POST", path: "/api/agent/v1/actions", kind: "mail.summarize" },
    },
  ],
  preferences: {
    version: 4,
    theme: "system",
    reduced_motion: false,
    language: "pl",
    time_zone: "Europe/Warsaw",
    start_app: "home",
    date_format: "dd.mm.yyyy",
    week_start: 1,
    single_key_shortcuts: true,
  },
  unread_count: 3,
  degraded: [],
  links: {
    home: "https://home.danaco-nexus.pl/",
    profile: "https://home.danaco-nexus.pl/account",
    security: "https://home.danaco-nexus.pl/security",
    devices: "https://home.danaco-nexus.pl/devices",
    billing: "https://home.danaco-nexus.pl/billing",
    help: "https://danaco-nexus.pl/help/mail",
    support: "https://home.danaco-nexus.pl/support?from=mail",
    notifications: "https://home.danaco-nexus.pl/notifications",
    premium: "https://home.danaco-nexus.pl/premium?from=shell",
    logout: "/api/mail/v1/auth/logout",
  },
};

describe("schemat ShellContext v1 (kontrakt schematu shell-context.schema.json)", () => {
  it("przykład z rozdziału „Powłoka nawigacji — kontrakt” (pole org_id, active true przy planie premium) przechodzi walidację", () => {
    expect(contextErrors(EXAMPLE_FROM_ARCHITECTURE)).toEqual([]);
  });

  it("przykład z polem org zamiast org_id jest odrzucany", () => {
    const withOrg: Record<string, unknown> = { ...EXAMPLE_FROM_ARCHITECTURE, org: null };
    delete withOrg["org_id"];
    expect(contextErrors(withOrg).length).toBeGreaterThan(0);
  });

  it("przykład z planem premium i active false jest odrzucany", () => {
    expect(contextErrors({ ...EXAMPLE_FROM_ARCHITECTURE, active: false }).length).toBeGreaterThan(
      0,
    );
  });

  it.each(fixtureNames("valid"))("plik wzorcowy valid/%s przechodzi walidację", (name) => {
    expect(contextErrors(readFixture("valid", name))).toEqual([]);
  });

  it.each(fixtureNames("invalid"))("plik wzorcowy invalid/%s jest odrzucany", (name) => {
    expect(contextErrors(readFixture("invalid", name)).length).toBeGreaterThan(0);
  });
});

describe("apps/design-gallery/extensions/premium.json", () => {
  const file = JSON.parse(
    readFileSync(new URL("../../../apps/design-gallery/extensions/premium.json", import.meta.url), "utf8"),
  ) as {
    app: string;
    extensions: { id: string; place: { placement: string }; free_behavior: string }[];
  };

  it("przechodzi walidację schematem premium-extensions.schema.json", () => {
    expect(premiumFileErrors(file)).toEqual([]);
  });

  it(`deklaruje punkt dla każdej z 6 wartości placement z rozdziału „Komponent slotu punktów rozszerzeń”`, () => {
    const placements = file.extensions.map((point) => point.place.placement).sort();
    expect(placements).toEqual(
      [
        "context_menu",
        "dashboard_card",
        "empty_state",
        "search_results",
        "side_panel",
        "toolbar",
      ].sort(),
    );
  });

  it("nie zawiera punktu shell.bar.agent, który jest elementem powłoki", () => {
    expect(file.extensions.some((point) => point.id.includes("shell.bar"))).toBe(false);
  });

  it("jest odrzucany, gdy brak wymaganego zakresu nexus.agent", () => {
    const broken = structuredClone(file);
    (broken.extensions[0] as unknown as { required_scopes: string[] }).required_scopes = [
      "nexus.mail",
    ];
    expect(premiumFileErrors(broken).length).toBeGreaterThan(0);
  });
});

describe("katalog problemów (kontrakt katalogu błędów RFC 9457)", () => {
  it("zna typy premium-required i plan-limit-exceeded oraz wartości reason używane przez baner", () => {
    for (const reason of [
      "plan_without_ai",
      "account_unverified",
      "account_trial",
      "subscription_ended",
      "plan_not_business",
    ]) {
      expect(problemBody("premium-required", { reason }).status).toBe(402);
    }
    expect(problemBody("plan-limit-exceeded", { limit_name: "x" }).status).toBe(429);
    expect(() => problemBody("wymyslony-typ")).toThrow();
    expect(() => problemBody("premium-required", { nieznane_pole: 1 })).toThrow();
    expect(() => problemBody("premium-required", { reason: "trial_not_allowed" })).toThrow();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
