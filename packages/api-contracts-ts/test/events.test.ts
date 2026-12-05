// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/test/events.test.ts
// Responsibility:   Implements events.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { contractsDir, loadJson } from "../src/contracts-data.js";
import { buildEnvelope, defaultCatalog, EnvelopeError, findForbiddenFields, uuid7, type Envelope } from "../src/index.js";

function example(type: string): Envelope {
  const file = join(contractsDir(), "events", `${type}.v1.json`);
  return structuredClone(JSON.parse(readFileSync(file, "utf-8")).examples[0]) as Envelope;
}

describe("uuid7", () => {
  it("ma wersję 7, wariant 10 i rośnie z czasem", () => {
    const random = Uint8Array.from({ length: 10 }, (_, i) => i);
    const first = uuid7(1000, random);
    const later = uuid7(2000, random);
    expect(first[14]).toBe("7");
    expect("89ab").toContain(first[19] as string);
    expect(first < later).toBe(true);
  });
});

describe("katalog zdarzeń", () => {
  it("waliduje każdy opublikowany przykład (typy z rejestru)", () => {
    const registry = loadJson<{ types: { type: string }[] }>("events/registry.json");
    const catalog = defaultCatalog();
    expect([...catalog.types()].sort()).toEqual(registry.types.map((entry) => entry.type).sort());
    for (const type of catalog.types()) catalog.validate(example(type));
  });

  it("buildEnvelope zwraca poprawną kopertę", () => {
    const sample = example("identity.account.created");
    const envelope = buildEnvelope({
      type: sample.type,
      source: sample["source"] as string,
      subject: sample["subject"] as string,
      data: sample.data as Record<string, unknown>,
      requestId: sample["request_id"] as string,
    });
    expect(envelope.data_version).toBe(1);
    expect(String(envelope["time"])).toMatch(/Z$/);
  });

  it("odrzuca nieznany typ, pole spoza kontraktu i brak pola koperty", () => {
    const catalog = defaultCatalog();
    expect(() => catalog.validate({ ...example("identity.account.created"), type: "identity.nie.istnieje" })).toThrow(EnvelopeError);
    const extra = example("identity.account.created");
    (extra.data as Record<string, unknown>)["pole_spoza_kontraktu"] = 1;
    expect(() => catalog.validate(extra)).toThrow(EnvelopeError);
    const missing = example("identity.account.created");
    delete missing["id"];
    expect(() => catalog.validate(missing)).toThrow(EnvelopeError);
  });

  it("znajduje pola zakazane rekurencyjnie z wyjątkami", () => {
    expect(findForbiddenFields("home.profile.changed", { a: [{ body: 1 }] })).toEqual(["/a/0/body"]);
    expect(findForbiddenFields("identity.account.created", { email: "x" })).toEqual([]);
    expect(findForbiddenFields("home.profile.changed", { email: "x" })).toEqual(["/email"]);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
