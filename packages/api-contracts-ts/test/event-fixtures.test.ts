// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/test/event-fixtures.test.ts
// Responsibility:   Implements event-fixtures.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { Ajv2020 } from "ajv/dist/2020.js";
import { describe, expect, it } from "vitest";
import { findForbiddenFields } from "../src/index.js";

const contractsRoot = join(dirname(fileURLToPath(import.meta.url)), "..", "..", "..", "contracts");
const eventsDir = join(contractsRoot, "schemas", "events");
const fixturesDir = join(contractsRoot, "fixtures", "events");

const readJson = (path: string): unknown => JSON.parse(readFileSync(path, "utf-8"));
const fixtureNames = (kind: "valid" | "invalid"): string[] =>
  readdirSync(join(fixturesDir, kind)).filter((name) => name.endsWith(".json")).sort();

const ajv = new Ajv2020({ allErrors: true, strict: false });
const envelope = ajv.compile(readJson(join(eventsDir, "envelope.schema.json")) as object);
const registry = ajv.compile(readJson(join(eventsDir, "registry.schema.json")) as object);

function failsSchema(name: string, document: unknown): boolean {
  const validate = name.startsWith("registry-") ? registry : envelope;
  return !validate(document);
}

function isRejected(name: string, document: unknown): boolean {
  const failed = failsSchema(name, document);
  if (failed || name.startsWith("registry-")) return failed;
  const { type, data } = document as { type: string; data: unknown };
  return findForbiddenFields(type, data).length > 0;
}

describe("fixtures schematów zdarzeń (ajv)", () => {
  it("ma co najmniej 20 plików odrzucanych", () => {
    expect(fixtureNames("invalid").length).toBeGreaterThanOrEqual(20);
  });

  it.each(fixtureNames("valid"))("przyjmuje valid/%s", (name) => {
    expect(isRejected(name, readJson(join(fixturesDir, "valid", name)))).toBe(false);
  });

  it.each(fixtureNames("invalid"))("odrzuca invalid/%s", (name) => {
    expect(isRejected(name, readJson(join(fixturesDir, "invalid", name)))).toBe(true);
  });

  it.each(fixtureNames("invalid").filter((name) => name.startsWith("envelope-field-forbidden-")))(
    "koperta %s przechodzi schemat i jest odrzucana regułą pól zakazanych",
    (name) => {
      expect(failsSchema(name, readJson(join(fixturesDir, "invalid", name)))).toBe(false);
    },
  );
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
