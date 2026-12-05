// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/resilience.test.ts
// Responsibility:   Implements resilience.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect } from "vitest";
import { Consumer, DEFAULT_CONFIG } from "../src/consumer.js";
import { OutboxRelay } from "../src/relay.js";
import { servicesAvailable, test, publishToOutbox, waitFor } from "./support/bus.js";
import { pendingCount, publish, rawClient, Recorder } from "./support/consumer-tools.js";
import { FILE_GROUP, fileEvent } from "./support/samples.js";

const STREAM = "nexus:events:cloud";
const CLAIM_DEADLINE_MS = 90_000;
const DRAIN_DEADLINE_MS = 60_000;
const OUTAGE_MS = Number(process.env["DANACO_NEXUS_2_EVENTS_TEST_OUTAGE_SECONDS"] ?? "70") * 1000;
const TOTAL_EVENTS = 10_000;
const BATCH = 500;

async function countRows(pool: import("pg").Pool, query: string): Promise<number> {
  return Number((await pool.query(query)).rows[0].count);
}

describe.skipIf(!servicesAvailable)("scenariusze awarii", () => {
  test(
    "zabity konsument traci wpis, a inny go przejmuje w 90 sekund",
    { timeout: 150_000 },
    async ({ database, valkey }) => {
      const envelope = fileEvent();
      await publish(database, valkey, [envelope]);
      const dying = rawClient(valkey);
      await dying.call("XGROUP", "CREATE", STREAM, FILE_GROUP, "0", "MKSTREAM");
      const taken = (await dying.call("XREADGROUP", "GROUP", FILE_GROUP, "zabity", "COUNT", "1", "STREAMS", STREAM, ">")) as unknown[];
      expect(taken).toHaveLength(1);
      dying.disconnect();
      const killedAt = Date.now();
      const handler = new Recorder();
      const rescuer = new Consumer({
        group: FILE_GROUP,
        handler: handler.handle,
        settings: valkey.settings(),
        pool: database.pool,
        config: { blockMs: 500 },
      });
      const running = rescuer.run();
      try {
        await waitFor(() => handler.seen.length > 0, CLAIM_DEADLINE_MS + 5_000, 500);
        expect(Date.now() - killedAt).toBeLessThanOrEqual(CLAIM_DEADLINE_MS);
        expect(handler.seen).toEqual([envelope["id"]]);
        const client = rawClient(valkey);
        expect(await pendingCount(client, STREAM, FILE_GROUP)).toBe(0);
        client.disconnect();
      } finally {
        rescuer.stop();
        await running;
        await rescuer.close();
      }
      expect(DEFAULT_CONFIG.claimMinIdleMs + DEFAULT_CONFIG.claimIntervalMs).toBeLessThanOrEqual(CLAIM_DEADLINE_MS);
    },
  );

  test(
    "restart Valkey z AOF nie gubi żadnego z dziesięciu tysięcy zdarzeń",
    { timeout: 180_000 },
    async ({ database, valkey }) => {
      const ids: string[] = [];
      for (let sent = 0; sent < TOTAL_EVENTS; sent += BATCH) {
        const batch = Array.from({ length: BATCH }, () => fileEvent());
        ids.push(...batch.map((item) => String(item["id"])));
        await publishToOutbox(database.pool, batch);
      }
      const relay = new OutboxRelay({ databaseUrl: database.url, settings: valkey.settings() });
      while ((await relay.publishPending()) > 0);
      await relay.close();
      const handled = new Set<string>();
      const handle = async (item: Record<string, unknown>): Promise<void> => {
        handled.add(String(item["id"]));
      };
      const config = { blockMs: 200, batchSize: BATCH };
      const first = new Consumer({ group: FILE_GROUP, handler: handle, settings: valkey.settings(), pool: database.pool, config });
      await first.ensureGroups();
      while (handled.size < TOTAL_EVENTS / 2) await first.readOnce();
      await first.close();
      await valkey.restart();
      const client = rawClient(valkey);
      expect(await client.call("XLEN", STREAM)).toBe(TOTAL_EVENTS);
      client.disconnect();
      const second = new Consumer({ group: FILE_GROUP, handler: handle, settings: valkey.settings(), pool: database.pool, config });
      while (handled.size < TOTAL_EVENTS) expect(await second.readOnce()).toBeGreaterThan(0);
      await second.close();
      expect(handled).toEqual(new Set(ids));
      expect(await countRows(database.pool, "SELECT count(*) FROM app.processed_events")).toBe(TOTAL_EVENTS);
    },
  );

  test(
    "przerwa szyny nie gubi zdarzeń, a outbox opróżnia się w 60 sekund",
    { timeout: OUTAGE_MS + DRAIN_DEADLINE_MS + 60_000 },
    async ({ database, valkey }) => {
      const relay = new OutboxRelay({ databaseUrl: database.url, settings: valkey.settings() });
      await valkey.stop();
      const running = relay.run();
      let total = 0;
      const started = Date.now();
      while (Date.now() - started < OUTAGE_MS) {
        await publishToOutbox(database.pool, Array.from({ length: 20 }, () => fileEvent()));
        total += 20;
        await new Promise((resolve) => setTimeout(resolve, 5_000));
      }
      expect(await countRows(database.pool, "SELECT count(*) FROM app.event_outbox")).toBe(total);
      await valkey.start();
      const restoredAt = Date.now();
      try {
        await waitFor(
          async () => (await countRows(database.pool, "SELECT count(*) FROM app.event_outbox WHERE published_at IS NULL")) === 0,
          DRAIN_DEADLINE_MS + 5_000,
          500,
        );
        expect(Date.now() - restoredAt).toBeLessThanOrEqual(DRAIN_DEADLINE_MS);
      } finally {
        relay.stop();
        await running;
        await relay.close();
      }
      const client = rawClient(valkey);
      expect(await client.call("XLEN", STREAM)).toBe(total);
      client.disconnect();
    },
  );
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
