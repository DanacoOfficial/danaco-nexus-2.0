// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-entitlements-ts/src/messages.ts
// Responsibility:   Implements messages.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { PlanCode, PremiumRequiredReason } from "./problems.ts";

export const SERVICE_NAMES: Readonly<Record<string, string>> = {
  agent: "Agent Nexus",
  ai: "Nexus AI",
  memory: "Nexus Memory",
  workspace: "Nexus Workspace",
  builder: "Nexus Builder",
  studio: "Nexus Studio",
  video: "Nexus Video",
  audio: "Nexus Audio",
  agents: "Nexus Agents",
};

export const FALLBACK_SERVICE_NAME = "Ta funkcja";

export const PLAN_NAMES: Readonly<Partial<Record<PlanCode, string>>> = {
  standard: "Personal Standard",
  premium: "Personal Premium",
  professional: "Professional",
  business: "Business",
  ultra: "Ultra AI",
};

export const NEXT_PLAN: Readonly<Partial<Record<PlanCode, PlanCode>>> = {
  free: "standard",
  standard: "premium",
  premium: "professional",
  professional: "ultra",
  business: "ultra",
};

export const PREMIUM_REQUIRED_MESSAGES: Readonly<
  Record<PremiumRequiredReason, { title: (service: string) => string; action: string }>
> = {
  plan_without_ai: {
    title: (service) => `${service} jest w planach z Agentem Nexus.`,
    action: "Zobacz plany",
  },
  account_unverified: {
    title: () => "Potwierdź adres e-mail, aby korzystać z tej funkcji.",
    action: "Potwierdź adres e-mail",
  },
  account_trial: {
    title: () => "Konto próbne nie obejmuje tej funkcji.",
    action: "Załóż bezpłatne konto",
  },
  subscription_ended: {
    title: () => "Twój plan wygasł. Twoje dane są zachowane.",
    action: "Wznów plan",
  },
  plan_not_business: {
    title: (service) => `${service} jest w planie Business.`,
    action: "Przejdź na Business",
  },
};

export const CHANGE_PLAN_ACTION = "Zmień plan";

export function upgradeActionLabel(plan: PlanCode): string {
  const name = PLAN_NAMES[plan];
  return name === undefined ? CHANGE_PLAN_ACTION : `Przejdź na ${name}`;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
