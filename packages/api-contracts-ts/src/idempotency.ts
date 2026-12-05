// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/idempotency.ts
// Responsibility:   Implements idempotency.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { createHash } from "node:crypto";
import { ProblemError } from "./problems.js";

export const IDEMPOTENCY_HEADER = "Idempotency-Key";
export const REPLAYED_HEADER = "Idempotent-Replayed";
export const TTL_SECONDS = 24 * 3600;
export const IN_PROGRESS_RETRY_SECONDS = 1;
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export interface StoredResponse {
  status: number;
  headers: Record<string, string>;
  body: Uint8Array;
}

export interface IdempotencyRecord {
  fingerprint: string;
  response: StoredResponse | null;
  expiresAt: number;
}

export interface IdempotencyStore {
  /** Rezerwuje klucz; zwraca istniejący, nieprzeterminowany zapis albo `null`, gdy zarezerwowano nowy. */
  reserve(scope: string, fingerprint: string, ttlSeconds: number): IdempotencyRecord | null;
  complete(scope: string, response: StoredResponse): void;
  release(scope: string): void;
}

/** Magazyn w pamięci procesu; składnik w produkcji podaje własny magazyn w swojej bazie. */
export class InMemoryIdempotencyStore implements IdempotencyStore {
  private readonly records = new Map<string, IdempotencyRecord>();

  constructor(private readonly clock: () => number = () => Date.now() / 1000) {}

  reserve(scope: string, fingerprint: string, ttlSeconds: number): IdempotencyRecord | null {
    const existing = this.records.get(scope);
    if (existing !== undefined && existing.expiresAt > this.clock()) return existing;
    this.records.set(scope, { fingerprint, response: null, expiresAt: this.clock() + ttlSeconds });
    return null;
  }

  complete(scope: string, response: StoredResponse): void {
    const record = this.records.get(scope);
    if (record !== undefined) record.response = response;
  }

  release(scope: string): void {
    this.records.delete(scope);
  }
}

export interface IdempotencyDecision {
  scope: string;
  replay: StoredResponse | null;
}

export const replayHeaders = (decision: IdempotencyDecision): Record<string, string> =>
  decision.replay === null ? {} : { [REPLAYED_HEADER]: "true" };

function invalidKey(code: string, detail: string): ProblemError {
  return new ProblemError("validation-failed", detail, {
    errors: [{ pointer: `#/header/${IDEMPOTENCY_HEADER}`, detail, code }],
  });
}

export interface BeginInput {
  principal: string;
  method: string;
  path: string;
  key: string | null | undefined;
  body: Uint8Array | string;
  required?: boolean;
}

export class IdempotencyGuard {
  constructor(
    private readonly store: IdempotencyStore,
    private readonly ttlSeconds: number = TTL_SECONDS,
  ) {}

  begin(input: BeginInput): IdempotencyDecision | null {
    const { key } = input;
    if (key === null || key === undefined) {
      if (input.required ?? true) {
        throw invalidKey("idempotency_key_required", "Nagłówek Idempotency-Key jest wymagany.");
      }
      return null;
    }
    if (!UUID.test(key)) throw invalidKey("idempotency_key_invalid", "Idempotency-Key musi być identyfikatorem UUID.");
    const scope = `${input.principal}|${input.method.toUpperCase()} ${input.path}|${key.toLowerCase()}`;
    const fingerprint = createHash("sha256").update(input.body).digest("hex");
    const existing = this.store.reserve(scope, fingerprint, this.ttlSeconds);
    if (existing === null) return { scope, replay: null };
    if (existing.fingerprint !== fingerprint) {
      throw new ProblemError("idempotency-key-reused", "Ten klucz idempotencji został już użyty z inną treścią żądania.");
    }
    if (existing.response === null) {
      throw new ProblemError("conflict", "Żądanie z tym kluczem jest jeszcze przetwarzane.", {
        conflict: "idempotency_in_progress",
        retry_after_seconds: IN_PROGRESS_RETRY_SECONDS,
      });
    }
    return { scope, replay: existing.response };
  }

  complete(decision: IdempotencyDecision, response: StoredResponse): void {
    this.store.complete(decision.scope, response);
  }

  release(decision: IdempotencyDecision): void {
    this.store.release(decision.scope);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
