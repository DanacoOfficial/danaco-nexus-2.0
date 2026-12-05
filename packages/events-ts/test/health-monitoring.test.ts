// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/health-monitoring.test.ts
// Responsibility:   Implements health-monitoring.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect, it } from "vitest";
import { connect } from "../src/connection.js";
import { ERROR_SECONDS, WARNING_SECONDS, checkBus, levelFor } from "../src/health.js";
import { Metrics } from "../src/metrics.js";
import { entryAgeSeconds } from "../src/monitoring.js";
import { delay, publishToOutbox, servicesAvailable, test } from "./support/bus.js";
import { addRaw, makeConsumer, rawClient, Recorder } from "./support/consumer-tools.js";
import { FILE_GROUP, fileEvent } from "./support/samples.js";

const STREAM = "nexus:events:cloud";
const failing = async (): Promise<void> => {
  throw new Error("błąd");
};

describe("poziomy gotowości", () => {
  it("wiek wpisu pochodzi z milisekund identyfikatora", () => {
    const now = Date.now() / 1000;
    const age = entryAgeSeconds(`${Math.trunc((now - 10) * 1000)}-0`, now);
    expect(age).toBeGreaterThan(9);
    expect(age).toBeLessThan(11);
    expect(entryAgeSeconds(`${Math.trunc((now + 50) * 1000)}-0`, now)).toBe(0);
  });

  it("progi poziomów", () => {
    expect(levelFor(WARNING_SECONDS)).toBe("ok");
    expect(levelFor(WARNING_SECONDS + 1)).toBe("warning");
    expect(levelFor(ERROR_SECONDS + 1)).toBe("error");
  });
});

describe.skipIf(!servicesAvailable)("monitoring szyny", () => {
  test("metryki grupy liczą niepotwierdzone i niedostarczone wpisy", async ({ valkey }) => {
    const client = rawClient(valkey);
    const metrics = new Metrics("photos");
    const consumer = makeConsumer(valkey, failing, { metrics });
    await consumer.ensureGroups();
    await addRaw(client, STREAM, fileEvent());
    await consumer.refreshMetrics();
    expect(metrics.render()).toContain(`nexus_events_lag_seconds{component="photos",group="${FILE_GROUP}"}`);
    await consumer.readOnce();
    await delay(1100);
    await consumer.refreshMetrics();
    const text = metrics.render();
    expect(text).toContain(`nexus_events_pending{component="photos",group="${FILE_GROUP}"} 1`);
    const lagLine = text.split("\n").find((line) => line.startsWith("nexus_events_lag_seconds{")) as string;
    expect(Number(lagLine.split(" ").at(-1))).toBeGreaterThanOrEqual(1);
    expect(text).toContain(`nexus_events_stream_bytes{component="photos",stream="${STREAM}"}`);
    client.disconnect();
    await consumer.close();
  });

  test("stan niedostarczonych wpisów dla grupy bez odczytu", async ({ valkey }) => {
    const client = rawClient(valkey);
    const consumer = makeConsumer(valkey, new Recorder().handle);
    await consumer.ensureGroups();
    await addRaw(client, STREAM, fileEvent());
    await delay(1100);
    const report = await checkBus(client, null, [consumer]);
    expect(report.group_lag_seconds?.[FILE_GROUP]).toBeGreaterThanOrEqual(1);
    expect(report.status).toBe("ok");
    client.disconnect();
    await consumer.close();
  });

  test("gotowość ostrzega o starym wierszu outboksu", async ({ database, valkey }) => {
    const client = rawClient(valkey);
    expect(await checkBus(client, database.pool)).toEqual({
      status: "ok",
      valkey: true,
      outbox_oldest_seconds: 0,
      group_lag_seconds: {},
    });
    await publishToOutbox(database.pool, [fileEvent()]);
    for (const [age, status] of [
      [WARNING_SECONDS + 60, "warning"],
      [ERROR_SECONDS + 60, "error"],
    ] as const) {
      await database.pool.query("UPDATE app.event_outbox SET created_at = now() - make_interval(secs => $1)", [age]);
      expect((await checkBus(client, database.pool)).status).toBe(status);
    }
    client.disconnect();
  });

  test("gotowość zgłasza błąd przy braku szyny", async ({ valkey }) => {
    const client = connect(valkey.settings());
    await client.ping();
    await valkey.stop();
    expect(await checkBus(client, null)).toEqual({ status: "error", valkey: false });
    client.disconnect();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
