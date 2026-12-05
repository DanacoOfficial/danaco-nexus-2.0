// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/billing-entitlements-ts/src/index.ts
// Responsibility:   Implements index.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export { bannerPropsFromProblem } from "./banner.ts";
export type { BannerAction, BannerContext, BannerProps, BannerUsage } from "./banner.ts";
export {
  PLAN_LIMIT_TYPE,
  PREMIUM_REQUIRED_REASONS,
  PREMIUM_REQUIRED_TYPE,
  isPlanLimitProblem,
  isPremiumRequiredProblem,
} from "./problems.ts";
export type {
  EntitlementProblem,
  PlanCode,
  PlanLimitProblem,
  PremiumRequiredProblem,
  PremiumRequiredReason,
} from "./problems.ts";

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
