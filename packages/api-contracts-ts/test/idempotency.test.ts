// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/test/idempotency.test.ts
// Responsibility:   Implements idempotency.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { IdempotencyGuard, InMemoryIdempotencyStore, replayHeaders, TTL_SECONDS, type StoredResponse } from "../src/index.js";

const KEY = "0f1d2c3b-4a59-4e8f-9b7a-0c1d2e3f4a5b";
const RESPONSE: StoredResponse = { status: 201, headers: { "Content-Type": "application/json" }, body: new Uint8Array() };

const guard = (clock?: () => number) => new IdempotencyGuard(new InMemoryIdempotencyStore(clock ?? (() => 0)));
const begin = (g: IdempotencyGuard, overrides: Partial<Parameters<IdempotencyGuard["begin"]>[0]> = {}) =>
  g.begin({ principal: "u1", method: "post", path: "/x", key: KEY, body: "a", ...overrides });

describe("IdempotencyGuard", () => {
  it("pierwsze żądanie przechodzi, powtórka oddaje zapisaną odpowiedź", () => {
    const g = guard();
    const decision = begin(g)!;
    expect(decision.replay).toBeNull();
    g.complete(decision, RESPONSE);
    const again = begin(g)!;
    expect(again.replay).toEqual(RESPONSE);
    expect(replayHeaders(again)).toEqual({ "Idempotent-Replayed": "true" });
  });

  it("ten sam klucz z inną treścią jest odrzucony", () => {
    const g = guard();
    g.complete(begin(g)!, RESPONSE);
    expect(() => begin(g, { body: "b" })).toThrowError(expect.objectContaining({ code: "idempotency-key-reused" }));
  });

  it("żądanie w toku daje konflikt z Retry-After", () => {
    const g = guard();
    begin(g);
    expect(() => begin(g)).toThrowError(expect.objectContaining({ code: "conflict" }));
  });

  it("zwolniony klucz można użyć ponownie", () => {
    const g = guard();
    g.release(begin(g)!);
    expect(begin(g)!.replay).toBeNull();
  });

  it("zapis wygasa po TTL", () => {
    let now = 0;
    const g = guard(() => now);
    g.complete(begin(g)!, RESPONSE);
    now = TTL_SECONDS + 1;
    expect(begin(g)!.replay).toBeNull();
  });

  it("odbiorca i ścieżka rozdzielają zakresy", () => {
    const g = guard();
    g.complete(begin(g)!, RESPONSE);
    expect(begin(g, { principal: "u2" })!.replay).toBeNull();
  });

  it.each([null, "nie-uuid"])("brak albo zły klucz (%j) to błąd walidacji", (key) => {
    expect(() => begin(guard(), { key })).toThrowError(expect.objectContaining({ code: "validation-failed" }));
  });

  it("opcjonalny klucz może być pominięty", () => {
    expect(begin(guard(), { key: null, required: false })).toBeNull();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
