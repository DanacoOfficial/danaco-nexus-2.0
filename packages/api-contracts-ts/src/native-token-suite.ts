// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/native-token-suite.ts
// Responsibility:   Implements native-token-suite.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { problemViolations, type ContractCase, type Sender } from "./contract-suite.js";

/**
 * Test zgodności trybu tokenowego BFF (dokument „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, rozdział „Tryb tokenowy BFF”), uruchamiany przez repozytorium.
 * Test wysyła żądania do `authenticate()`: z tokenem klienta natywnego (`azp` = `nexus-home-android`) i
 * przeglądarkowego jako Bearer.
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

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
