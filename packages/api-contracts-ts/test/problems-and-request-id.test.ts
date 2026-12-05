// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/test/problems-and-request-id.test.ts
// Responsibility:   Implements problems-and-request-id.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import {
  checkProblemDocument,
  internalError,
  isValidRequestId,
  problemCatalog,
  ProblemError,
  resolveRequestId,
  responseHeaders,
  UnknownProblemType,
} from "../src/index.js";

describe("X-Request-Id", () => {
  it("zachowuje poprawny identyfikator i zamienia na małe litery", () => {
    const value = "0F1D2C3B-4A59-4E8F-9B7A-0C1D2E3F4A5B";
    expect(resolveRequestId({ "x-request-id": value })).toBe(value.toLowerCase());
  });

  it.each([{}, { "X-Request-Id": "nie-uuid" }, { "X-Request-Id": "" }])("nadaje nowy dla %j", (headers) => {
    expect(isValidRequestId(resolveRequestId(headers))).toBe(true);
  });

  it("dodaje nagłówek odpowiedzi", () => {
    expect(responseHeaders("abc")).toEqual({ "X-Request-Id": "abc" });
  });
});

describe("problem+json", () => {
  it("katalog ma 19 typów", () => {
    expect(problemCatalog().size).toBe(19);
  });

  it("dokument ma pola wspólne i rozszerzenia zgodne z katalogiem", () => {
    const error = new ProblemError("plan-limit-exceeded", "Limit planu.", { limit_name: "storage", plan: "free" });
    const document = error.document("/api/cloud/v1/files", "r-1");
    expect(document["status"]).toBe(429);
    expect(String(document["type"])).toMatch(/\/plan-limit-exceeded$/);
    expect(document["limit_name"]).toBe("storage");
    expect(checkProblemDocument(document)).toEqual([]);
  });

  it("odrzuca nieznany typ, obce rozszerzenie, wartość spoza enum i brak wymaganego", () => {
    expect(() => new ProblemError("nie-ma-takiego", "x")).toThrow(UnknownProblemType);
    expect(() => new ProblemError("not-found", "x", { dodatkowe: 1 })).toThrow(/niedozwolone/);
    expect(() => new ProblemError("authentication-required", "x", { reason: "wymyslony" })).toThrow(/spoza/);
    expect(() => new ProblemError("validation-failed", "x")).toThrow(/brak wymaganych/);
  });

  it("Retry-After wynika z rozszerzenia", () => {
    const error = new ProblemError("too-many-requests", "x", { retry_after_seconds: 7, limit_scope: "ip" });
    expect(error.headers()).toEqual({ "Content-Type": "application/problem+json", "Retry-After": "7" });
  });

  it("błąd wewnętrzny nie ujawnia przyczyny", () => {
    expect(internalError().status).toBe(500);
  });

  it("zgłasza naruszenia dokumentu", () => {
    const issues = checkProblemDocument({ type: "https://obcy.example/x", title: "t", status: 400, detail: "d" });
    expect(issues.some((i) => i.startsWith("brak pola"))).toBe(true);
    expect(issues.some((i) => i.includes("spoza katalogu"))).toBe(true);
    const document = new ProblemError("not-found", "x").document("/a", "r");
    expect(checkProblemDocument({ ...document, status: 400, title: "inny" })).toHaveLength(2);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
