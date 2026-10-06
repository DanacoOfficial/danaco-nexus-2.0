import { problemViolations, type ContractCase, type Sender } from "./contract-suite.js";

/**
 * Test zgodności trybu tokenowego BFF (r09 rozdz. 5.4), uruchamiany przez repozytorium na własnym API.
 * Dwa żądania do trasy chronionej `authenticate()`: z tokenem klienta natywnego (`azp` =
 * `nexus-home-android`) oraz z tokenem klienta przeglądarkowego użytym jako Bearer.
 */
export interface NativeTokenTarget extends Sender {
  nativeAccepted: ContractCase;
  webClientRejected: ContractCase;
}

export async function nativeTokenViolations(target: NativeTokenTarget): Promise<string[]> {
  const issues: string[] = [];
  const accepted = await target.send(target.nativeAccepted);
  if (accepted.status < 200 || accepted.status >= 300) {
    const { method, path } = target.nativeAccepted;
    issues.push(`token klienta natywnego odrzucony: status ${accepted.status} zamiast 2xx (${method} ${path})`);
  }
  issues.push(...(await problemViolations(target, target.webClientRejected, 401)));
  const rejected = await target.send(target.webClientRejected);
  const document = (rejected.body ?? {}) as Record<string, unknown>;
  if (rejected.status === 401 && document["reason"] !== "token_invalid") {
    issues.push("odpowiedź 401 na token klienta przeglądarkowego bez reason=token_invalid");
  }
  return issues;
}

export async function assertNativeToken(target: NativeTokenTarget): Promise<void> {
  const issues = await nativeTokenViolations(target);
  if (issues.length > 0) throw new Error(`naruszenia trybu tokenowego:\n${issues.join("\n")}`);
}
