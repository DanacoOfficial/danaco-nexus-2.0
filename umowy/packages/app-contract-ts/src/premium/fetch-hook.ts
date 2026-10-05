import type { EgressGuard } from "./guard.js";

let original: typeof fetch | undefined;

/**
 * Globalny `fetch` zamienia wyjątek przechwytywacza undici na ogólny `TypeError`,
 * dlatego w trybie `fail` naruszenie jest zgłaszane przed wysłaniem, z własnym typem błędu.
 */
export function installFetchGuard(guard: EgressGuard): void {
  uninstallFetchGuard();
  if (guard.mode !== "fail") {
    return;
  }
  const native = globalThis.fetch;
  original = native;
  globalThis.fetch = async (input, init) => {
    guard.check(input instanceof Request ? input.url : String(input));
    return native(input, init);
  };
}

export function uninstallFetchGuard(): void {
  if (original !== undefined) {
    globalThis.fetch = original;
    original = undefined;
  }
}
