// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-entitlements-ts/src/problems.ts
// Responsibility:   Implements problems.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export const PREMIUM_REQUIRED_TYPE = "https://danaco-nexus.pl/problemy/premium-required";
export const PLAN_LIMIT_TYPE = "https://danaco-nexus.pl/problemy/plan-limit-exceeded";

export const PREMIUM_REQUIRED_REASONS = [
  "plan_without_ai",
  "plan_not_business",
  "account_unverified",
  "account_trial",
  "subscription_ended",
] as const;

export type PremiumRequiredReason = (typeof PREMIUM_REQUIRED_REASONS)[number];

export type PlanCode =
  | "free"
  | "standard"
  | "premium"
  | "professional"
  | "business"
  | "ultra"
  | "internal_unlimited";

interface ProblemDetails {
  title: string;
  detail?: string;
  instance?: string;
  request_id?: string;
}

export interface PremiumRequiredProblem extends ProblemDetails {
  type: typeof PREMIUM_REQUIRED_TYPE;
  status: 402;
  service: string;
  reason: PremiumRequiredReason;
  upgrade_url: string;
  required_tier?: "premium" | "business";
}

export interface PlanLimitProblem extends ProblemDetails {
  type: typeof PLAN_LIMIT_TYPE;
  status: 429;
  limit_name: string;
  limit: number;
  used: number;
  requested?: number;
  unit: string;
  plan: PlanCode;
  upgrade_url: string;
  upgrade_to?: PlanCode | null;
  manage_url?: string;
}

export type EntitlementProblem = PremiumRequiredProblem | PlanLimitProblem;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

export function isPremiumRequiredProblem(value: unknown): value is PremiumRequiredProblem {
  return (
    isRecord(value) &&
    value["type"] === PREMIUM_REQUIRED_TYPE &&
    typeof value["service"] === "string" &&
    typeof value["upgrade_url"] === "string"
  );
}

export function isPlanLimitProblem(value: unknown): value is PlanLimitProblem {
  return (
    isRecord(value) &&
    value["type"] === PLAN_LIMIT_TYPE &&
    typeof value["limit"] === "number" &&
    typeof value["used"] === "number" &&
    typeof value["unit"] === "string" &&
    typeof value["upgrade_url"] === "string"
  );
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
