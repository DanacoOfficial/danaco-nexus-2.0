import type { ShellState } from "../core/index.ts";

/** Czas, po którym komunikat w pasku znika. */
export const NOTICE_MS = 6000;
export const EMPTY_STATE: ShellState = {
  status: "loading",
  context: null,
  cached: null,
  problem: null,
  sessionExpired: null,
  fetchedAt: null,
};

export function nullableNumber(value: string | null): number | null {
  if (value === null || value === "") return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}
