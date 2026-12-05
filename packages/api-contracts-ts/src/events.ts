// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/events.ts
// Responsibility:   Implements events.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { randomBytes } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { Ajv2020 } from "ajv/dist/2020.js";
import { contractsDir, loadJson } from "./contracts-data.js";

const SCHEMA_FILE = /^(?<type>[a-z][a-z0-9_.]*)\.v(?<version>\d+)\.json$/;
const ENVELOPE_SCHEMA = "envelope.schema.json";
const FORBIDDEN_FIELDS_FILE = "events/forbidden-fields.json";

export class EnvelopeError extends Error {
  constructor(readonly errors: string[]) {
    super(errors.join("; "));
  }
}

export type Envelope = Record<string, unknown> & { type: string; data_version: number; data: unknown };

/** Funkcja zwraca UUIDv7 (RFC 9562): 48 bitów czasu w ms, wersja 7, wariant 10, reszta losowa. */
export function uuid7(unixMs: number = Date.now(), random: Uint8Array = randomBytes(10)): string {
  const bytes = Buffer.alloc(16);
  bytes.writeUIntBE(unixMs, 0, 6);
  bytes[6] = 0x70 | ((random[0] ?? 0) & 0x0f);
  bytes[7] = random[1] ?? 0;
  bytes[8] = 0x80 | ((random[2] ?? 0) & 0x3f);
  for (let i = 9; i < 16; i += 1) bytes[i] = random[i - 6] ?? 0;
  const hex = bytes.toString("hex");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

interface ForbiddenRules {
  fields: string[];
  exceptions: { field: string; types: string[] }[];
}

function exceptionApplies(types: string[], eventType: string): boolean {
  return types.some((p) => p === eventType || (p.endsWith("*") && eventType.startsWith(p.slice(0, -1))));
}

function* walkKeys(node: unknown, prefix = ""): Generator<[string, string]> {
  if (Array.isArray(node)) {
    for (const [index, item] of node.entries()) yield* walkKeys(item, `${prefix}/${index}`);
  } else if (node !== null && typeof node === "object") {
    for (const [key, value] of Object.entries(node)) {
      yield [`${prefix}/${key}`, key];
      yield* walkKeys(value, `${prefix}/${key}`);
    }
  }
}

/** Funkcja zwraca ścieżki pól `data` o nazwach z `forbidden-fields.json` (z wyjątkami per typ). */
export function findForbiddenFields(eventType: string, data: unknown): string[] {
  const rules = loadJson<ForbiddenRules>(FORBIDDEN_FIELDS_FILE);
  const allowed = new Set(rules.exceptions.filter((e) => exceptionApplies(e.types, eventType)).map((e) => e.field));
  const forbidden = new Set(rules.fields.filter((field) => !allowed.has(field)));
  return [...walkKeys(data)].filter(([, name]) => forbidden.has(name)).map(([path]) => path);
}

/** Zbiór schematów `<typ>.v<n>.json` z katalogu; waliduje całe koperty. */
export class EventCatalog {
  private readonly ajv = new Ajv2020({ allErrors: true, strict: false });
  private readonly versions = new Map<string, string>();
  private readonly envelopeId: string;

  constructor(directory: string) {
    this.envelopeId = "";
    for (const name of readdirSync(directory).filter((n) => n.endsWith(".json")).sort()) {
      const schema = JSON.parse(readFileSync(join(directory, name), "utf-8")) as { $id?: string };
      if (schema.$id === undefined) continue;
      this.ajv.addSchema(schema);
      if (name === ENVELOPE_SCHEMA) this.envelopeId = schema.$id;
      const match = SCHEMA_FILE.exec(name);
      if (match?.groups) this.versions.set(`${match.groups["type"]}@${match.groups["version"]}`, schema.$id);
    }
  }

  types(): ReadonlySet<string> {
    return new Set([...this.versions.keys()].map((key) => key.split("@")[0] as string));
  }

  validate(envelope: Envelope): void {
    const errors = this.errors(envelope);
    if (errors.length > 0) throw new EnvelopeError(errors);
  }

  private errors(envelope: Envelope): string[] {
    const base = this.ajv.getSchema(this.envelopeId);
    if (base === undefined) return ["brak schematu koperty"];
    if (!base(envelope)) return formatErrors(base.errors);
    const id = this.versions.get(`${envelope.type}@${envelope.data_version}`);
    const validate = id === undefined ? undefined : this.ajv.getSchema(id);
    if (validate === undefined) return [`nieznany typ albo wersja zdarzenia: ${envelope.type} v${envelope.data_version}`];
    const errors = validate(envelope) ? [] : formatErrors(validate.errors);
    const forbidden = findForbiddenFields(envelope.type, envelope.data).map((p) => `/data${p}: pole zakazane`);
    return [...errors, ...forbidden];
  }
}

function formatErrors(errors: { instancePath: string; message?: string }[] | null | undefined): string[] {
  return (errors ?? []).map((e) => `${e.instancePath || "/"}: ${e.message ?? "błąd schematu"}`);
}

let defaultCatalogInstance: EventCatalog | undefined;

export function defaultCatalog(): EventCatalog {
  defaultCatalogInstance ??= new EventCatalog(join(contractsDir(), "events"));
  return defaultCatalogInstance;
}

export interface BuildEnvelopeInput {
  type: string;
  source: string;
  data: Record<string, unknown>;
  subject?: string | null;
  requestId?: string | null;
  dataVersion?: number;
  id?: string;
  time?: string;
  catalog?: EventCatalog;
}

export function buildEnvelope(input: BuildEnvelopeInput): Envelope {
  const envelope: Envelope = {
    id: input.id ?? uuid7(),
    type: input.type,
    source: input.source,
    subject: input.subject ?? null,
    time: input.time ?? new Date().toISOString(),
    data_version: input.dataVersion ?? 1,
    request_id: input.requestId ?? null,
    data: input.data,
  };
  (input.catalog ?? defaultCatalog()).validate(envelope);
  return envelope;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
