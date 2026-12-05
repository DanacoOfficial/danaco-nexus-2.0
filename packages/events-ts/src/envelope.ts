// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/envelope.ts
// Responsibility:   Implements envelope.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Ajv2020 } from "ajv/dist/2020.js";
import { buildEnvelope, type Envelope, loadJson } from "@nexus/api-contracts";
import { defaultRegistry, type EventRegistry } from "./registry.js";

export const MAX_ENVELOPE_BYTES = 8 * 1024;
export const ENVELOPE_FIELD = "envelope";
const ENVELOPE_SCHEMA_FILE = "events/envelope.schema.json";

/** Koperta odczytana ze strumienia nie spełnia schematu koperty. */
export class InvalidEnvelopeError extends Error {}

export type { Envelope };

export interface BuildEventInput {
  type: string;
  source: string;
  subject: string | null;
  data: Record<string, unknown>;
  requestId?: string | null;
  dataVersion?: number;
  registry?: EventRegistry;
}

/** Funkcja zwraca JSON UTF-8 koperty w postaci identycznej z `encode_envelope` biblioteki Python. */
export function encodeEnvelope(envelope: Envelope): string {
  return JSON.stringify(envelope);
}

/** Funkcja buduje kopertę typu z rejestru; wersja `data` jest domyślnie bieżącą wersją z rejestru. */
export function buildEvent(input: BuildEventInput): Envelope {
  const entry = (input.registry ?? defaultRegistry()).checkPublication(input.type, input.source);
  if (entry.objectIdRequired && !("object_id" in input.data)) {
    throw new Error(`typ ${input.type} wymaga data.object_id`);
  }
  const envelope = buildEnvelope({
    type: input.type,
    source: input.source,
    subject: input.subject,
    data: input.data,
    requestId: input.requestId ?? null,
    dataVersion: input.dataVersion ?? entry.dataVersion,
  });
  if (Buffer.byteLength(encodeEnvelope(envelope), "utf-8") > MAX_ENVELOPE_BYTES) {
    throw new Error(`koperta ${input.type} przekracza ${MAX_ENVELOPE_BYTES} bajtów`);
  }
  return envelope;
}

let envelopeValidator: ReturnType<Ajv2020["compile"]> | undefined;

function validator(): ReturnType<Ajv2020["compile"]> {
  envelopeValidator ??= new Ajv2020({ allErrors: true, strict: false }).compile(
    loadJson<object>(ENVELOPE_SCHEMA_FILE),
  );
  return envelopeValidator;
}

/** Koperta ze strumienia; pełny schemat `data` sprawdził wydawca, tu sama koperta. */
export function parseEnvelope(raw: string): Envelope {
  let envelope: unknown;
  try {
    envelope = JSON.parse(raw);
  } catch (error) {
    throw new InvalidEnvelopeError(`koperta nie jest poprawnym JSON: ${(error as Error).message}`);
  }
  const validate = validator();
  if (!validate(envelope)) {
    const messages = (validate.errors ?? []).map((e) => `${e.instancePath || "/"}: ${e.message ?? "błąd schematu"}`);
    throw new InvalidEnvelopeError(messages.join("; "));
  }
  return envelope as Envelope;
}

export function encodeForStream(envelope: Envelope | string): Record<string, string> {
  return { [ENVELOPE_FIELD]: typeof envelope === "string" ? envelope : encodeEnvelope(envelope) };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
