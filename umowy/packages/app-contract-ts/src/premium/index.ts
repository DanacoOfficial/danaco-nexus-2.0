export { activateEgressGuard, deactivateEgressGuard, type ActivationOptions } from "./activation.js";
export { EgressGuard, PremiumEgressViolation, VIOLATIONS_METRIC } from "./guard.js";
export { EgressTargets, loadTargets, type Target } from "./matcher.js";
export { ENVIRONMENT_VARIABLE, modeFromEnvironment, type GuardMode } from "./mode.js";
