// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
export { activateEgressGuard, deactivateEgressGuard, type ActivationOptions } from "./activation.js";
export { EgressGuard, PremiumEgressViolation, VIOLATIONS_METRIC } from "./guard.js";
export { EgressTargets, loadTargets, type Target } from "./matcher.js";
export { ENVIRONMENT_VARIABLE, modeFromEnvironment, type GuardMode } from "./mode.js";
