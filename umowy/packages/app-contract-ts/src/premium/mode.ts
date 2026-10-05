export const ENVIRONMENT_VARIABLE = "NEXUS_PREMIUM_EGRESS_GUARD";

export type GuardMode = "off" | "warn" | "fail";

const MODES: readonly GuardMode[] = ["off", "warn", "fail"];

export function modeFromEnvironment(
  environment: Readonly<Record<string, string | undefined>> = process.env,
): GuardMode {
  const value = (environment[ENVIRONMENT_VARIABLE] ?? "off").trim().toLowerCase();
  const mode = MODES.find((candidate) => candidate === value);
  if (mode === undefined) {
    throw new Error(`${ENVIRONMENT_VARIABLE}=${JSON.stringify(value)}: dozwolone wartości to ${MODES.join(", ")}`);
  }
  return mode;
}
