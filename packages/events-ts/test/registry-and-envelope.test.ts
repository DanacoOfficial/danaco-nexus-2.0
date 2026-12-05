// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/registry-and-envelope.test.ts
// Responsibility:   Implements registry-and-envelope.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { buildEvent, encodeEnvelope, InvalidEnvelopeError, parseEnvelope } from "../src/envelope.js";
import { defaultRegistry, RegistryViolationError } from "../src/registry.js";
import { FILE_DATA, FILE_SOURCE, FILE_TYPE, fileEvent, SUBJECT } from "./support/samples.js";

describe("koperta z rejestru", () => {
  it("ma wersję danych z rejestru i przechodzi schemat", () => {
    const envelope = fileEvent();
    expect(envelope.data_version).toBe(defaultRegistry().eventType(FILE_TYPE).dataVersion);
    expect(envelope["subject"]).toBe(SUBJECT);
    expect(parseEnvelope(encodeEnvelope(envelope))).toEqual(envelope);
  });

  it("odrzuca typ spoza rejestru", () => {
    expect(() => buildEvent({ type: "cloud.nic.nie_ma", source: FILE_SOURCE, subject: SUBJECT, data: {} })).toThrow(
      /spoza rejestru/,
    );
  });

  it("odrzuca źródło spoza listy", () => {
    expect(() => buildEvent({ type: FILE_TYPE, source: "nexus-mail/worker", subject: SUBJECT, data: FILE_DATA })).toThrow(
      RegistryViolationError,
    );
  });

  it("wymaga object_id tam, gdzie rejestr go wymaga", () => {
    const { object_id: _omitted, ...data } = FILE_DATA;
    expect(() => buildEvent({ type: FILE_TYPE, source: FILE_SOURCE, subject: SUBJECT, data })).toThrow(/object_id/);
  });

  it("odrzuca pole zakazane w data", () => {
    expect(() => fileEvent({ data: { filename: "a.jpg" } })).toThrow(/zakazane/);
  });

  it("odrzuca zbyt dużą kopertę", () => {
    expect(() => fileEvent({ data: { etag: "x".repeat(9000) } })).toThrow();
  });
});

describe("odczyt koperty", () => {
  it("odrzuca niepoprawny JSON i niepoprawną kopertę", () => {
    expect(() => parseEnvelope("{nie json")).toThrow(/JSON/);
    expect(() => parseEnvelope(JSON.stringify({ id: "x" }))).toThrow(InvalidEnvelopeError);
    expect(() => parseEnvelope("[]")).toThrow(InvalidEnvelopeError);
  });
});

describe("rejestr", () => {
  it("strumienie grupy wynikają z listy konsumentów", () => {
    const registry = defaultRegistry();
    expect(registry.streamsOfGroup("photos.ingest")).toContain("cloud");
    expect(registry.groupOwner("photos.ingest")).toBe("photos");
    expect(registry.groupsOfComponent("photos")).toContain("photos.ingest");
    expect(() => registry.groupOwner("nie.ma")).toThrow(RegistryViolationError);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
