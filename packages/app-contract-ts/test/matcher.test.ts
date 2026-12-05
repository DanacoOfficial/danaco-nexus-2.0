// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/test/matcher.test.ts
// Responsibility:   Implements matcher.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { EgressTargets, modeFromEnvironment } from "../src/index.js";

const document = JSON.parse(
  readFileSync(new URL("../../../contracts/fixtures/extensions/premium-targets.json", import.meta.url), "utf-8"),
);

describe("dopasowanie celów usług Premium", () => {
  it.each([
    "https://agent.danaco-nexus.pl/api/agent/v1/actions",
    "https://AGENT.danaco-nexus.pl:8443/anything",
    "https://agent.danaco-nexus.pl/",
    "https://proxy.example.net/api/agent/v1/actions?x=1",
    "https://mail.danaco-nexus.pl/api/agent/./v1/actions",
    "https://mail.danaco-nexus.pl/api/mail/../agent/v1/actions",
    "https://mail.danaco-nexus.pl/api/%61gent/v1/actions",
    "https://memory.danaco-nexus.pl/api/memory/v1/",
  ])("wykrywa %s", (url) => {
    expect(new EgressTargets(document).find(url)).toBeDefined();
  });

  it.each([
    "https://mail.danaco-nexus.pl/api/mail/v1/messages",
    "https://danaco-nexus.pl/premium?from=mail.thread.summarize",
    "https://mail.danaco-nexus.pl/api/agentx/v1/actions",
    "https://agent.danaco-nexus.pl.example.net/health",
    "https://mail.danaco-nexus.pl/api/agent/v2/actions",
    "nie-adres",
  ])("pomija %s", (url) => {
    expect(new EgressTargets(document).find(url)).toBeUndefined();
  });

  it("ogranicza regułę hosta do base_path", () => {
    const withBasePath = {
      ...document,
      targets: document.targets.map((target: { id: string }) => ({
        ...target,
        host: "danaco-nexus.pl",
        base_path: `/${target.id}`,
      })),
    };
    const targets = new EgressTargets(withBasePath);
    expect(targets.find("https://danaco-nexus.pl/agent/panel")?.id).toBe("agent");
    expect(targets.find("https://danaco-nexus.pl/agent")?.id).toBe("agent");
    expect(targets.find("https://danaco-nexus.pl/agentx")).toBeUndefined();
    expect(targets.find("https://danaco-nexus.pl/mail")).toBeUndefined();
  });

  it("odrzuca dokument niezgodny ze schematem", () => {
    expect(() => new EgressTargets({ schema_version: 1, targets: [] })).toThrow(/niezgodny ze schematem/);
  });
});

describe("tryb strażnika", () => {
  it("domyślnie jest wyłączony", () => {
    expect(modeFromEnvironment({})).toBe("off");
  });

  it.each([["off"], ["warn"], ["fail"], [" FAIL "]])("odczytuje %j", (value) => {
    expect(modeFromEnvironment({ DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD: value })).toBe(value.trim().toLowerCase());
  });

  it("odrzuca nieznaną wartość", () => {
    expect(() => modeFromEnvironment({ DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD: "block" })).toThrow(/DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD/);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
