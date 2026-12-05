// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           apps/design-gallery/tests/shell/contracts.ts
// Responsibility:   Implements contracts.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { Ajv2020 } from "ajv/dist/2020.js";

const schemasDir = fileURLToPath(new URL("../../../../contracts/schemas/design/", import.meta.url));
const fixturesDir = fileURLToPath(
  new URL("../../../../contracts/fixtures/design/shell-context/", import.meta.url),
);

export function readContract(relative: string): unknown {
  return JSON.parse(readFileSync(`${schemasDir}${relative}`, "utf8"));
}

const ajv = new Ajv2020({ allErrors: true, strict: false });
const validateContext = ajv.compile(readContract("shell-context.schema.json") as object);
const validatePremiumFile = ajv.compile(readContract("premium-extensions.schema.json") as object);

export function contextErrors(value: unknown): string[] {
  return validateContext(value)
    ? []
    : (validateContext.errors ?? []).map((error) => `${error.instancePath} ${error.message ?? ""}`);
}

export function premiumFileErrors(value: unknown): string[] {
  return validatePremiumFile(value)
    ? []
    : (validatePremiumFile.errors ?? []).map(
        (error) => `${error.instancePath} ${error.message ?? ""}`,
      );
}

export function assertValidContext<T>(value: T): T {
  const errors = contextErrors(value);
  if (errors.length > 0)
    throw new Error(`Atrapa BFF zwraca kontekst niezgodny ze schematem: ${errors.join("; ")}`);
  return value;
}

export function fixtureNames(kind: "valid" | "invalid"): string[] {
  return readdirSync(`${fixturesDir}${kind}`).filter((name) =>
    name.endsWith(".json"),
  );
}

export function readFixture(kind: "valid" | "invalid", name: string): unknown {
  return JSON.parse(readFileSync(`${fixturesDir}${kind}/${name}`, "utf8"));
}

interface ProblemType {
  type: string;
  status: number;
  title: string;
  extensions: Record<string, { enum?: string[]; required?: boolean }>;
}

const catalog = readContract("problems.json") as { type_base_url: string; types: ProblemType[] };

/** Ciało problemu RFC 9457 zbudowane z katalogu `problems.json`; typ i pola muszą w nim istnieć. */
export function problemBody(
  type: string,
  fields: Record<string, unknown> = {},
): { status: number; body: Record<string, unknown> } {
  const entry = catalog.types.find((item) => item.type === type);
  if (entry === undefined) throw new Error(`Typ problemu ${type} nie istnieje w problems.json`);
  for (const [name, value] of Object.entries(fields)) {
    const rule = entry.extensions[name];
    if (rule === undefined) throw new Error(`Pole ${name} nie należy do problemu ${type}`);
    if (
      rule.enum !== undefined &&
      typeof value === "string" &&
      !rule.enum.includes(value) &&
      !value.startsWith("nieznana")
    ) {
      throw new Error(`Wartość ${value} spoza katalogu dla ${type}.${name}`);
    }
  }
  return {
    status: entry.status,
    body: {
      type: `${catalog.type_base_url}${type}`,
      title: entry.title,
      status: entry.status,
      ...fields,
    },
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
