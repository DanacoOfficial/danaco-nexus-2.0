// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-entitlements-ts/src/banner.ts
// Responsibility:   Implements banner.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  CHANGE_PLAN_ACTION,
  FALLBACK_SERVICE_NAME,
  NEXT_PLAN,
  PREMIUM_REQUIRED_MESSAGES,
  SERVICE_NAMES,
  upgradeActionLabel,
} from "./messages.ts";
import type { EntitlementProblem, PlanLimitProblem, PremiumRequiredProblem } from "./problems.ts";
import { PREMIUM_REQUIRED_REASONS } from "./problems.ts";
import { formatUsageLabel } from "./usage.ts";

export interface BannerAction {
  label: string;
  href: string;
}

export interface BannerUsage {
  used: number;
  limit: number;
  unit: string;
  label: string;
}

export interface BannerProps {
  kind: "premium-required" | "plan-limit";
  title: string;
  description?: string;
  action: BannerAction;
  usage?: BannerUsage;
}

export interface BannerContext {
  serviceNames?: Readonly<Record<string, string>>;
}

function serviceName(service: string, context: BannerContext): string {
  return context.serviceNames?.[service] ?? SERVICE_NAMES[service] ?? FALLBACK_SERVICE_NAME;
}

function premiumRequiredProps(
  problem: PremiumRequiredProblem,
  context: BannerContext,
): BannerProps {
  const reason = PREMIUM_REQUIRED_REASONS.includes(problem.reason)
    ? problem.reason
    : "plan_without_ai";
  const message = PREMIUM_REQUIRED_MESSAGES[reason];
  const props: BannerProps = {
    kind: "premium-required",
    title: message.title(serviceName(problem.service, context)),
    action: { label: message.action, href: problem.upgrade_url },
  };
  if (problem.detail !== undefined) props.description = problem.detail;
  return props;
}

function planLimitAction(problem: PlanLimitProblem): BannerAction {
  const target = problem.upgrade_to === undefined ? NEXT_PLAN[problem.plan] : problem.upgrade_to;
  return {
    label: target === null || target === undefined ? CHANGE_PLAN_ACTION : upgradeActionLabel(target),
    href: problem.upgrade_url,
  };
}

function planLimitProps(problem: PlanLimitProblem): BannerProps {
  return {
    kind: "plan-limit",
    title: problem.detail ?? problem.title,
    action: planLimitAction(problem),
    usage: {
      used: problem.used,
      limit: problem.limit,
      unit: problem.unit,
      label: formatUsageLabel(problem.used, problem.limit, problem.unit),
    },
  };
}

export function bannerPropsFromProblem(
  problem: EntitlementProblem,
  context: BannerContext = {},
): BannerProps {
  return problem.status === 402
    ? premiumRequiredProps(problem, context)
    : planLimitProps(problem);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
