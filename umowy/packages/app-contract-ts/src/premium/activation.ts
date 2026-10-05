import { EgressGuard } from "./guard.js";
import { installFetchGuard, uninstallFetchGuard } from "./fetch-hook.js";
import { loadTargets } from "./matcher.js";
import { modeFromEnvironment } from "./mode.js";
import { installUndiciGuard, uninstallUndiciGuard, type UndiciGlobals } from "./undici-hook.js";

export interface ActivationOptions {
  targetsFile: string;
  undici: UndiciGlobals;
  environment?: Readonly<Record<string, string | undefined>>;
}

export function activateEgressGuard(options: ActivationOptions): EgressGuard | undefined {
  const mode = modeFromEnvironment(options.environment);
  if (mode === "off") {
    return undefined;
  }
  const guard = new EgressGuard(loadTargets(options.targetsFile), mode);
  installUndiciGuard(guard, options.undici);
  installFetchGuard(guard);
  return guard;
}

export function deactivateEgressGuard(): void {
  uninstallFetchGuard();
  uninstallUndiciGuard();
}
