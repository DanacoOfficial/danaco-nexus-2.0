// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/app-contract-ts/test/guard.test.ts
// Responsibility:   Implements guard.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { fileURLToPath } from "node:url";
import * as undici from "undici";
import { afterEach, beforeAll, afterAll, describe, expect, it } from "vitest";
import {
  EgressGuard,
  PremiumEgressViolation,
  VIOLATIONS_METRIC,
  activateEgressGuard,
  deactivateEgressGuard,
  loadTargets,
} from "../src/index.js";

const TARGETS_FILE = fileURLToPath(new URL("../../../contracts/fixtures/extensions/premium-targets.json", import.meta.url));

let sink: Server;
let sinkOrigin: string;
let hits = 0;

beforeAll(async () => {
  sink = createServer((_, response) => {
    hits += 1;
    response.end("ok");
  });
  await new Promise<void>((resolve) => sink.listen(0, "127.0.0.1", resolve));
  sinkOrigin = `http://127.0.0.1:${(sink.address() as AddressInfo).port}`;
});

afterAll(() => new Promise((resolve) => sink.close(resolve)));

afterEach(() => {
  deactivateEgressGuard();
  hits = 0;
});

function activate(mode: string): EgressGuard {
  const guard = activateEgressGuard({
    targetsFile: TARGETS_FILE,
    undici,
    environment: { DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD: mode },
  });
  if (guard === undefined) {
    throw new Error("strażnik nieaktywny");
  }
  return guard;
}

const actionsUrl = () => `${sinkOrigin}/api/agent/v1/actions`;
const ownUrl = () => `${sinkOrigin}/api/mail/v1/messages`;

describe("strażnik wyjścia undici i fetch w trybie fail", () => {
  it("fetch zgłasza wyjątek i zlicza naruszenie", async () => {
    const guard = activate("fail");
    await expect(fetch(actionsUrl(), { method: "POST" })).rejects.toBeInstanceOf(PremiumEgressViolation);
    expect(guard.violations()).toBe(1);
    expect(guard.violations("agent")).toBe(1);
    expect(hits).toBe(0);
  });

  it("fetch z obiektem Request zgłasza wyjątek", async () => {
    const guard = activate("fail");
    await expect(fetch(new Request(actionsUrl()))).rejects.toBeInstanceOf(PremiumEgressViolation);
    expect(guard.violations()).toBe(1);
  });

  it("undici.request zgłasza wyjątek i zlicza naruszenie", async () => {
    const guard = activate("fail");
    await expect(undici.request(actionsUrl(), { method: "POST" })).rejects.toThrow(/usługi Premium agent/);
    expect(guard.violations()).toBe(1);
    expect(hits).toBe(0);
  });

  it("undici.fetch odrzuca żądanie i zlicza naruszenie", async () => {
    const guard = activate("fail");
    await expect(undici.fetch(actionsUrl())).rejects.toThrow();
    expect(guard.violations()).toBe(1);
    expect(hits).toBe(0);
  });

  it("własne żądania przechodzą bez naruszeń", async () => {
    const guard = activate("fail");
    expect((await fetch(ownUrl())).status).toBe(200);
    expect((await undici.request(ownUrl())).statusCode).toBe(200);
    expect(guard.violations()).toBe(0);
    expect(hits).toBe(2);
  });
});

describe("strażnik wyjścia w trybie warn", () => {
  it("zapisuje ostrzeżenie, zlicza raz i przepuszcza żądanie", async () => {
    const messages: string[] = [];
    const guard = new EgressGuard(loadTargets(TARGETS_FILE), "warn", (message) => messages.push(message));
    guard.check(actionsUrl());
    expect(messages).toHaveLength(1);
    expect(messages[0]).toContain("agent");
    expect(guard.violations()).toBe(1);
  });

  it.each([
    ["fetch", () => fetch(actionsUrl())],
    ["undici.request", () => undici.request(actionsUrl())],
  ])("%s przechodzi i zlicza dokładnie jedno naruszenie", async (_name, send) => {
    const guard = activate("warn");
    await send();
    expect(guard.violations()).toBe(1);
    expect(hits).toBe(1);
  });

  it("nie zapisuje zapytania w komunikacie", () => {
    const messages: string[] = [];
    new EgressGuard(loadTargets(TARGETS_FILE), "warn", (message) => messages.push(message)).check(
      `${actionsUrl()}?token=tajne`,
    );
    expect(messages.join()).not.toContain("tajne");
  });
});

describe("aktywacja", () => {
  it("tryb off nie instaluje strażnika", async () => {
    expect(activateEgressGuard({ targetsFile: TARGETS_FILE, undici, environment: {} })).toBeUndefined();
    expect((await fetch(actionsUrl())).status).toBe(200);
  });

  it("ponowna aktywacja nie układa strażników warstwami", async () => {
    const first = activate("warn");
    const second = activate("warn");
    await fetch(actionsUrl());
    expect([first.violations(), second.violations()]).toEqual([0, 1]);
  });

  it("brak pliku celów przerywa start", () => {
    expect(() =>
      activateEgressGuard({ targetsFile: "/nie/ma", undici, environment: { DANACO_NEXUS_2_PREMIUM_EGRESS_GUARD: "fail" } }),
    ).toThrow(/ENOENT/);
  });

  it("licznik jest wystawiany w formacie Prometheus", async () => {
    const guard = activate("warn");
    await fetch(actionsUrl());
    await fetch(`${sinkOrigin}/api/ai/v1/x`);
    const text = guard.metricsText();
    expect(text).toContain(`# TYPE ${VIOLATIONS_METRIC} counter`);
    expect(text).toContain(`${VIOLATIONS_METRIC}{target="agent"} 1`);
    expect(text).toContain(`${VIOLATIONS_METRIC}{target="ai"} 1`);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
