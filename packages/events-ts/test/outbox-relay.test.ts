// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/outbox-relay.test.ts
// Responsibility:   Implements outbox-relay.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { Valkey } from "iovalkey";
import { Metrics } from "../src/metrics.js";
import { BACKOFF_MAX_MS, nextBackoff, oldestPendingSeconds, OutboxRelay } from "../src/relay.js";
import { connect } from "../src/connection.js";
import { delay, publishToOutbox, servicesAvailable, test, waitFor, type Database } from "./support/bus.js";
import { fileEvent } from "./support/samples.js";

const STREAM = "nexus:events:cloud";

async function published(database: Database): Promise<number> {
  const { rows } = await database.pool.query("SELECT count(*)::int AS n FROM app.event_outbox WHERE published_at IS NOT NULL");
  return rows[0].n;
}

describe.skipIf(!servicesAvailable)("przekaźnik outboksu", () => {
  test("publikuje wpis w strumieniu", async ({ database, valkey }) => {
    const settings = valkey.settings();
    const relay = new OutboxRelay({ databaseUrl: database.url, settings, metrics: new Metrics("cloud") });
    const client: Valkey = connect(settings);
    try {
      expect(await relay.publishPending()).toBe(0);
      const envelope = fileEvent();
      await publishToOutbox(database.pool, [envelope]);
      expect(await relay.publishPending()).toBe(1);
      const entries = (await client.call("XRANGE", STREAM, "-", "+")) as [string, string[]][];
      expect(entries).toHaveLength(1);
      expect(entries[0]?.[1][1]).toContain(`"id":"${envelope["id"]}`);
      expect(await published(database)).toBe(1);
    } finally {
      client.disconnect();
      await relay.close();
    }
  });

  test("pg_notify budzi przekaźnik przed upływem sekundy", async ({ database, valkey }) => {
    const relay = new OutboxRelay({ databaseUrl: database.url, settings: valkey.settings() });
    const running = relay.run();
    try {
      await delay(1500);
      const started = Date.now();
      await publishToOutbox(database.pool, [fileEvent()]);
      await waitFor(async () => (await published(database)) === 1, 5000, 10);
      expect(Date.now() - started).toBeLessThan(900);
    } finally {
      relay.stop();
      await running;
      await relay.close();
    }
  });

  test("przerwa szyny zwiększa próby, a po powrocie outbox się opróżnia", async ({ database, valkey }) => {
    const relay = new OutboxRelay({ databaseUrl: database.url, settings: valkey.settings() });
    await publishToOutbox(database.pool, [fileEvent(), fileEvent(), fileEvent()]);
    await valkey.stop();
    await expect(relay.publishPending()).rejects.toThrow();
    const { rows } = await database.pool.query("SELECT attempts, last_error FROM app.event_outbox");
    expect(new Set(rows.map((r) => r.attempts))).toEqual(new Set([1]));
    expect(new Set(rows.map((r) => typeof r.last_error))).toEqual(new Set(["string"]));
    expect(await oldestPendingSeconds(database.pool)).toBeGreaterThan(0);
    await valkey.start();
    expect(await relay.publishPending()).toBe(3);
    await relay.close();
  });

  test("retencja usuwa tylko stare opublikowane wiersze", async ({ database, valkey }) => {
    const relay = new OutboxRelay({ databaseUrl: database.url, settings: valkey.settings() });
    await publishToOutbox(database.pool, [fileEvent(), fileEvent()]);
    await relay.publishPending();
    await publishToOutbox(database.pool, [fileEvent()]);
    await database.pool.query(
      "UPDATE app.event_outbox SET published_at = now() - interval '8 days' WHERE published_at IS NOT NULL",
    );
    expect(await relay.deletePublished()).toBe(2);
    expect((await database.pool.query("SELECT 1 FROM app.event_outbox")).rowCount).toBe(1);
    await relay.close();
  });
});

describe("harmonogram ponawiania", () => {
  it("rośnie wykładniczo do 30 s", () => {
    let delayMs = 1000;
    const schedule: number[] = [];
    while (schedule.reduce((a, b) => a + b, 0) < 300_000) {
      schedule.push(delayMs);
      delayMs = nextBackoff(delayMs);
    }
    expect(schedule.slice(0, 6)).toEqual([1000, 2000, 4000, 8000, 16000, 30000]);
    expect(Math.max(...schedule)).toBe(BACKOFF_MAX_MS);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
