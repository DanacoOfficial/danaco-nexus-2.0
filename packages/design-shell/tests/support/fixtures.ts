// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/tests/support/fixtures.ts
// Responsibility:   Implements fixtures.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { ShellContext } from "../../src/core/types.ts";

/** Funkcja zwraca kontekst konta Free w Nexus Mail, zgodny ze schematem `shell-context.schema.json`. */
export function freeContext(overrides: Partial<ShellContext> = {}): ShellContext {
  return {
    context_version: 1,
    user: {
      name: "Jan Kowalski",
      email: "jan@nexus.mail.pl",
      email_verified: true,
      initials: "JK",
      picture_url: null,
    },
    plan: "free",
    active: true,
    tier: "free",
    org_id: null,
    paid_state: "none",
    upgrade_to: "standard",
    services: [],
    registry_version: "20261210-091500-5e6f7a8b",
    apps: [
      app("home", "Nexus Home", "home", 0),
      app("mail", "Nexus Mail", "free", 10),
      app("search", "Nexus Search", "free", 20),
      { ...app("agent", "Agent Nexus", "premium", 200), state: "locked", plan: "premium" },
    ],
    extensions: [],
    preferences: {
      version: 7,
      theme: "system",
      reduced_motion: false,
      language: "pl",
      time_zone: "Europe/Warsaw",
      start_app: "home",
      date_format: "dd.mm.yyyy",
      week_start: 1,
      single_key_shortcuts: true,
    },
    unread_count: 2,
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
    degraded: [],
    ...overrides,
  };
}

/** Konto z planem Premium i usługami; punkt `mail.message.actions` ma jedno działanie Agenta. */
export function premiumContext(): ShellContext {
  const base = freeContext();
  return freeContext({
    plan: "premium",
    tier: "premium",
    paid_state: "active",
    upgrade_to: null,
    services: ["agent", "ai"],
    apps: base.apps.map((entry) =>
      entry.kind === "premium" ? { ...entry, state: "available" } : entry,
    ),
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
  });
}

function app(id: string, name: string, kind: "home" | "free" | "premium", order: number) {
  return {
    id,
    product_name: name,
    kind,
    category: "Komunikacja",
    summary: "Opis aplikacji",
    url: `https://${id}.danaco-nexus.pl/`,
    icon: `app-${id}`,
    plan: "free" as const,
    order,
    status: "available" as const,
    state: "available" as const,
    maintenance_message: null,
    position: order,
    pinned: false,
  };
}

export function jsonResponse(
  body: unknown,
  status = 200,
  headers: Record<string, string> = {},
): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json", ...headers },
  });
}

export function memoryStorage(initial: Record<string, string> = {}) {
  const data = new Map(Object.entries(initial));
  return {
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => void data.set(key, value),
    removeItem: (key: string) => void data.delete(key),
    data,
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
