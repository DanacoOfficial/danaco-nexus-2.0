// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/consumer.test.ts
// Responsibility:   Implements consumer.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect } from "vitest";
import type { Envelope } from "../src/envelope.js";
import { Metrics } from "../src/metrics.js";
import { pairsToObject } from "../src/valkey-reply.js";
import { Consumer, DEFAULT_CONFIG } from "../src/consumer.js";
import { RegistryViolationError } from "../src/registry.js";
import { delay, servicesAvailable, test, waitFor } from "./support/bus.js";
import { addRaw, makeConsumer, pendingCount, publish, rawClient, Recorder } from "./support/consumer-tools.js";
import { FILE_GROUP, fileEvent } from "./support/samples.js";

const STREAM = "nexus:events:cloud";
const DEAD = `nexus:events:dead:${FILE_GROUP}`;

describe.skipIf(!servicesAvailable)("konsument", () => {
  test("zdarzenie jest przetworzone raz i potwierdzone", async ({ database, valkey }) => {
    const envelope = fileEvent();
    await publish(database, valkey, [envelope]);
    const handler = new Recorder();
    const metrics = new Metrics("photos");
    const consumer = makeConsumer(valkey, handler.handle, { database, metrics });
    const client = rawClient(valkey);
    await consumer.ensureGroups();
    await consumer.ensureGroups();
    expect(await consumer.readOnce()).toBe(1);
    expect(handler.seen).toEqual([envelope["id"]]);
    expect(await pendingCount(client, STREAM, FILE_GROUP)).toBe(0);
    expect(metrics.render()).toContain('group="photos.ingest",type="cloud.file.created"} 1');
    client.disconnect();
    await consumer.close();
  });

  test("podwójne dostarczenie daje jeden skutek", async ({ database, valkey }) => {
    const envelope = fileEvent();
    await publish(database, valkey, [envelope]);
    const client = rawClient(valkey);
    await addRaw(client, STREAM, envelope);
    const handler = new Recorder();
    const consumer = makeConsumer(valkey, handler.handle, { database });
    await consumer.ensureGroups();
    expect(await consumer.readOnce()).toBe(2);
    expect(handler.seen).toEqual([envelope["id"]]);
    expect((await database.pool.query("SELECT 1 FROM app.processed_events")).rowCount).toBe(1);
    client.disconnect();
    await consumer.close();
  });

  test("błąd obsługi wycofuje transakcję i zostawia wpis niepotwierdzony", async ({ database, valkey }) => {
    await publish(database, valkey, [fileEvent()]);
    const handler = new Recorder(1);
    const consumer = makeConsumer(valkey, handler.handle, { database });
    const client = rawClient(valkey);
    await consumer.ensureGroups();
    await consumer.readOnce();
    expect(await pendingCount(client, STREAM, FILE_GROUP)).toBe(1);
    expect((await database.pool.query("SELECT 1 FROM app.processed_events")).rowCount).toBe(0);
    await delay(100);
    expect(await consumer.recoverOnce()).toBe(1);
    expect(handler.seen).toHaveLength(1);
    expect(await pendingCount(client, STREAM, FILE_GROUP)).toBe(0);
    client.disconnect();
    await consumer.close();
  });

  test("dziesięć błędów przenosi wpis do strumienia martwych", async ({ database, valkey }) => {
    const envelope = fileEvent();
    await publish(database, valkey, [envelope]);
    const metrics = new Metrics("photos");
    const consumer = makeConsumer(valkey, new Recorder(99).handle, { database, metrics });
    const client = rawClient(valkey);
    await consumer.ensureGroups();
    await consumer.readOnce();
    for (let attempt = 0; attempt < 9; attempt += 1) {
      await delay(60);
      await consumer.recoverOnce();
    }
    const dead = (await client.call("XRANGE", DEAD, "-", "+")) as [string, string[]][];
    expect(dead).toHaveLength(1);
    const fields = pairsToObject(dead[0]?.[1]);
    expect(JSON.parse(fields["envelope"] as string).id).toBe(envelope["id"]);
    expect(fields["group"]).toBe(FILE_GROUP);
    expect(fields["error"]).toBe("Error");
    expect(fields["failed_at"]).toMatch(/Z$/);
    expect(await pendingCount(client, STREAM, FILE_GROUP)).toBe(0);
    expect(metrics.render()).toContain(`nexus_events_dead_total{component="photos",group="${FILE_GROUP}"} 1`);
    client.disconnect();
    await consumer.close();
  });

  test("niepoprawna koperta trafia od razu do martwych", async ({ valkey }) => {
    const client = rawClient(valkey);
    await addRaw(client, STREAM, "{nie json");
    const consumer = makeConsumer(valkey, new Recorder().handle);
    await consumer.ensureGroups();
    await consumer.readOnce();
    expect(await client.call("XLEN", DEAD)).toBe(1);
    client.disconnect();
    await consumer.close();
  });

  test("wyższa wersja danych zwiększa licznik i jest dostarczona", async ({ valkey }) => {
    const envelope: Envelope = { ...fileEvent(), data_version: 2 };
    const client = rawClient(valkey);
    await addRaw(client, STREAM, envelope);
    const handler = new Recorder();
    const metrics = new Metrics("photos");
    const consumer = makeConsumer(valkey, handler.handle, { metrics });
    await consumer.ensureGroups();
    await consumer.readOnce();
    expect(handler.seen).toEqual([envelope["id"]]);
    expect(metrics.render()).toContain("nexus_events_unknown_version_total");
    expect(metrics.render()).toContain('type="cloud.file.created"} 1');
    client.disconnect();
    await consumer.close();
  });

  test("deduplikacja kluczem bez bazy i ponowienie po błędzie", async ({ valkey }) => {
    const envelope = fileEvent();
    const client = rawClient(valkey);
    for (let i = 0; i < 2; i += 1) await addRaw(client, STREAM, envelope);
    const handler = new Recorder(1);
    const consumer = makeConsumer(valkey, handler.handle);
    await consumer.ensureGroups();
    await consumer.readOnce();
    await delay(100);
    await consumer.recoverOnce();
    expect(handler.seen).toEqual([envelope["id"]]);
    const key = `nexus:dedup:${FILE_GROUP}:${envelope["id"]}`;
    expect(await client.get(key)).toBe("done");
    const ttl = await client.ttl(key);
    expect(ttl > 0 && ttl <= 691200).toBe(true);
    client.disconnect();
    await consumer.close();
  });

  test("usunięty ze strumienia wpis oczekujący jest potwierdzany", async ({ valkey }) => {
    const client = rawClient(valkey);
    const consumer = makeConsumer(valkey, new Recorder(9).handle);
    await consumer.ensureGroups();
    const entryId = await addRaw(client, STREAM, fileEvent());
    await consumer.readOnce();
    await client.call("XDEL", STREAM, entryId);
    await delay(100);
    await consumer.recoverOnce();
    expect(await pendingCount(client, STREAM, FILE_GROUP)).toBe(0);
    client.disconnect();
    await consumer.close();
  });

  test("brak grupy po utracie strumienia jest zakładany ponownie", async ({ valkey }) => {
    const client = rawClient(valkey);
    const consumer = makeConsumer(valkey, new Recorder().handle);
    await consumer.ensureGroups();
    await client.del(STREAM);
    expect(await consumer.readOnce()).toBe(0);
    const groups = (await client.call("XINFO", "GROUPS", STREAM)) as string[][];
    expect(groups.some((row) => row[1] === FILE_GROUP)).toBe(true);
    client.disconnect();
    await consumer.close();
  });

  test("pętla run przetwarza i zatrzymuje się", async ({ valkey }) => {
    const client = rawClient(valkey);
    const handler = new Recorder();
    const consumer = makeConsumer(valkey, handler.handle, { metrics: new Metrics("photos") });
    const running = consumer.run();
    await delay(300);
    await addRaw(client, STREAM, fileEvent());
    await waitFor(() => handler.seen.length === 1, 5000);
    consumer.stop();
    await running;
    client.disconnect();
    await consumer.close();
  });

  test("pętla run przetrwa przerwę szyny", async ({ valkey }) => {
    const handler = new Recorder();
    const consumer = makeConsumer(valkey, handler.handle);
    const running = consumer.run();
    await delay(300);
    await valkey.stop();
    await delay(500);
    await valkey.start();
    const client = rawClient(valkey);
    await addRaw(client, STREAM, fileEvent());
    await waitFor(() => handler.seen.length === 1, 15_000);
    consumer.stop();
    await running;
    client.disconnect();
    await consumer.close();
  });

  test("nieznana grupa jest odrzucona", async ({ valkey }) => {
    expect(() => makeConsumer(valkey, new Recorder().handle, { group: "nie.ma" })).toThrow(RegistryViolationError);
  });

  test("limit czasu odczytu jest dłuższy niż oczekiwanie na nowe wpisy", async ({ valkey }) => {
    const consumer = new Consumer({ group: FILE_GROUP, handler: new Recorder().handle, settings: valkey.settings() });
    const timeout = (consumer as unknown as { reader: { options: { commandTimeout: number } } }).reader.options.commandTimeout;
    expect(timeout).toBeGreaterThan(DEFAULT_CONFIG.blockMs);
    await consumer.close();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
