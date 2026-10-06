export const RESTART_CLOSE_CODE = 1012;
export const SESSION_REJECTED_CLOSE_CODES: ReadonlySet<number> = new Set([4401, 4403]);

const RESTART_MAX_DELAY_MS = 2000;
const BASE_DELAY_MS = 1000;
const MAX_DELAY_MS = 30_000;

/** Po restarcie procesu klient wraca od razu z losowym opóźnieniem 0-2 s; w pozostałych przypadkach opóźnienie rośnie wykładniczo z rozrzutem. */
export function reconnectDelay(code: number, attempt: number, random: () => number): number {
  if (code === RESTART_CLOSE_CODE) {
    return random() * RESTART_MAX_DELAY_MS;
  }
  const ceiling = Math.min(MAX_DELAY_MS, BASE_DELAY_MS * 2 ** attempt);
  return ceiling / 2 + (random() * ceiling) / 2;
}
