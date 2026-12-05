// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/test/routes-deprecation-outbox.test.ts
// Responsibility:   Implements routes-deprecation-outbox.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import {
  assertLifecycle,
  checkClientAllowed,
  clientsOf,
  deprecationHeaders,
  isInternalRoute,
  isSunset,
  outboxDowngradeSql,
  outboxUpgradeSql,
  routesWithoutClients,
  sunsetError,
  type VersionLifecycle,
} from "../src/index.js";

describe("trasy wewnętrzne", () => {
  it("rozpoznaje trasy wewnętrzne", () => {
    expect(isInternalRoute("post", "/api/mail/v1/internal/sync")).toBe(true);
    expect(isInternalRoute("GET", "/api/billing/v1/entitlements/{sub}")).toBe(true);
    expect(isInternalRoute("post", "/oauth/introspect")).toBe(true);
    expect(isInternalRoute("get", "/api/mail/v1/messages")).toBe(false);
  });

  it("zgłasza trasy bez listy klientów", () => {
    const spec = {
      paths: {
        "/api/mail/v1/internal/a": { post: { "x-nexus-clients": ["nexus-cloud"] } },
        "/api/mail/v1/internal/b": { post: {} },
        "/api/mail/v1/internal/c": { get: { "x-nexus-clients": [] } },
        "/api/mail/v1/messages": { get: {} },
      },
    };
    expect(routesWithoutClients(spec)).toEqual(["GET /api/mail/v1/internal/c", "POST /api/mail/v1/internal/b"]);
    expect(clientsOf(spec, "POST", "/api/mail/v1/internal/a")).toEqual(["nexus-cloud"]);
  });

  it.each([null, "nexus-obcy"])("klient %j spoza listy dostaje odmowę", (client) => {
    expect(() => checkClientAllowed(["nexus-cloud"], client)).toThrowError(
      expect.objectContaining({ extensions: { reason: "client_not_allowed" } }),
    );
    expect(() => checkClientAllowed(["nexus-cloud"], "nexus-cloud")).not.toThrow();
  });
});

const lifecycle = (days: number, audience: VersionLifecycle["audience"] = "browser"): VersionLifecycle => {
  const deprecatedAt = new Date("2026-01-01T00:00:00Z");
  return {
    deprecatedAt,
    sunsetAt: new Date(deprecatedAt.getTime() + days * 86_400_000),
    documentationUrl: "https://docs.example/v1",
    audience,
    successor: "v2",
  };
};

describe("wycofanie wersji", () => {
  it("nagłówki i moment wygaśnięcia", () => {
    const item = assertLifecycle(lifecycle(90));
    const headers = deprecationHeaders(item);
    expect(headers["Deprecation"]).toBe(`@${item.deprecatedAt.getTime() / 1000}`);
    expect(headers["Sunset"]).toMatch(/GMT$/);
    expect(headers["Link"]).toBe('<https://docs.example/v1>; rel="deprecation"');
    expect(isSunset(item, new Date(item.sunsetAt.getTime() - 1000))).toBe(false);
    expect(isSunset(item, item.sunsetAt)).toBe(true);
    expect(sunsetError(item).extensions).toEqual({ successor: "v2" });
  });

  it("egzekwuje minimalne okresy", () => {
    expect(() => assertLifecycle(lifecycle(89))).toThrow(/krótszy/);
    expect(() => assertLifecycle(lifecycle(179, "native"))).toThrow(/krótszy/);
    expect(() => assertLifecycle(lifecycle(180, "native"))).not.toThrow();
  });
});

describe("migracja event_outbox", () => {
  it("tworzy i usuwa obie tabele w podanym schemacie", () => {
    const up = outboxUpgradeSql("mail");
    expect(up).toContain("CREATE TABLE mail.event_outbox");
    expect(up).toContain("envelope jsonb NOT NULL");
    expect(up).toContain("WHERE published_at IS NULL");
    expect(up).toContain("PRIMARY KEY (group_name, event_id)");
    expect(outboxDowngradeSql("mail")).toContain("DROP TABLE mail.processed_events");
  });

  it("odrzuca niepoprawną nazwę schematu", () => {
    expect(() => outboxUpgradeSql("app; DROP TABLE x")).toThrow(/schematu/);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
