// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/account-lifecycle.test.ts
// Responsibility:   Implements account-lifecycle.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { createHash } from "node:crypto";
import { describe, expect, it } from "vitest";
import { onDeleted, onExportRequested, reprDigest, type Counts, type IdentityReceipts } from "../src/account-lifecycle.js";
import type { Consumer } from "../src/consumer.js";
import { buildEvent } from "../src/envelope.js";
import type { SqlExecutor } from "../src/sql.js";
import { delay, servicesAvailable, test, type Database } from "./support/bus.js";
import { makeConsumer, pendingCount, publish, rawClient } from "./support/consumer-tools.js";
import type { ValkeyInstance } from "./support/valkey-instance.js";
import { DELETION_ID, deletionEvent, SUBJECT } from "./support/samples.js";

const GROUP = "cloud.events";
const STREAM = "nexus:events:identity";
const OTHER_SUBJECT = "11111111-2222-4333-8444-555555555555";
const EXPORT_ID = "9b9d6f0e-1f7c-4c55-a0d2-9c1e7b5a4f21";

class FakeReceipts implements IdentityReceipts {
  deletions: [string, string, string, string, Counts][] = [];
  parts: [string, string, Uint8Array, string][] = [];

  constructor(private failTimes = 0) {}

  async sendDeletionReceipt(subject: string, component: string, deletionId: string, result: string, counts: Counts) {
    if (this.failTimes > 0) {
      this.failTimes -= 1;
      throw new Error("tożsamość niedostępna");
    }
    this.deletions.push([subject, component, deletionId, result, { ...counts }]);
  }

  async sendExportPart(exportId: string, component: string, archive: Uint8Array, digest: string) {
    this.parts.push([exportId, component, archive, digest]);
  }
}

/** Klasa przechowuje dane konta składnika w bazie: tabelę z wierszami konta i licznik wywołań usuwania. */
class AccountData {
  calls = 0;

  constructor(
    private readonly database: Database,
    private readonly fail = false,
  ) {}

  async prepare(): Promise<void> {
    await this.database.pool.query("CREATE TABLE app.files (sub uuid, name text)");
    await this.database.pool.query("INSERT INTO app.files VALUES ($1, 'a'), ($1, 'b')", [SUBJECT]);
  }

  delete = async (tx: SqlExecutor, subject: string): Promise<Counts> => {
    this.calls += 1;
    if (this.fail) throw new Error("magazyn niedostępny");
    const result = await tx.query("DELETE FROM app.files WHERE sub = $1", [subject]);
    return { files: result.rowCount ?? 0 };
  };

  async rows(subject = SUBJECT): Promise<number> {
    const { rows } = await this.database.pool.query("SELECT count(*)::int AS n FROM app.files WHERE sub = $1", [subject]);
    return rows[0].n;
  }
}

async function run(
  database: Database,
  valkey: ValkeyInstance,
  handler: Parameters<typeof makeConsumer>[1],
  envelopes: Parameters<typeof publish>[2],
): Promise<Consumer> {
  await publish(database, valkey, envelopes);
  const consumer = makeConsumer(valkey, handler, { database, group: GROUP });
  await consumer.ensureGroups();
  await consumer.readOnce();
  return consumer;
}

const pending = (valkey: ValkeyInstance) => {
  const client = rawClient(valkey);
  return pendingCount(client, STREAM, GROUP).finally(() => client.disconnect());
};

describe.skipIf(!servicesAvailable)("cykl życia konta", () => {
  test("usunięcie konta zeruje dane i wysyła jedno potwierdzenie", async ({ database, valkey }) => {
    const data = new AccountData(database);
    const receipts = new FakeReceipts();
    await data.prepare();
    const consumer = await run(database, valkey, onDeleted("cloud", data.delete, receipts), [deletionEvent()]);
    expect(await data.rows()).toBe(0);
    expect(receipts.deletions).toEqual([[SUBJECT, "cloud", DELETION_ID, "deleted", { files: 2 }]]);
    expect(await pending(valkey)).toBe(0);
    const { rows } = await database.pool.query("SELECT status FROM app.account_lifecycle_runs");
    expect(rows[0].status).toBe("receipt_sent");
    await consumer.close();
  });

  test("ponowna publikacja z tym samym deletion_id powtarza tylko potwierdzenie", async ({ database, valkey }) => {
    const data = new AccountData(database);
    const receipts = new FakeReceipts();
    await data.prepare();
    const handler = onDeleted("cloud", data.delete, receipts);
    const consumer = await run(database, valkey, handler, [deletionEvent(), deletionEvent()]);
    expect(data.calls).toBe(1);
    expect(receipts.deletions).toHaveLength(2);
    expect(receipts.deletions[0]).toEqual(receipts.deletions[1]);
    await consumer.close();
  });

  test("konto nieznane składnikowi dostaje potwierdzenie z zerowymi licznikami", async ({ database, valkey }) => {
    const data = new AccountData(database);
    const receipts = new FakeReceipts();
    await data.prepare();
    const handler = onDeleted("cloud", data.delete, receipts);
    const consumer = await run(database, valkey, handler, [deletionEvent(DELETION_ID, OTHER_SUBJECT)]);
    expect(receipts.deletions).toEqual([[OTHER_SUBJECT, "cloud", DELETION_ID, "deleted", { files: 0 }]]);
    expect(await data.rows()).toBe(2);
    await consumer.close();
  });

  test("magazyn niedostępny nie daje potwierdzenia ani XACK", async ({ database, valkey }) => {
    const data = new AccountData(database, true);
    const receipts = new FakeReceipts();
    await data.prepare();
    const consumer = await run(database, valkey, onDeleted("cloud", data.delete, receipts), [deletionEvent()]);
    expect(receipts.deletions).toEqual([]);
    expect(await pending(valkey)).toBe(1);
    expect(await data.rows()).toBe(2);
    await consumer.close();
  });

  test("nieudane potwierdzenie wraca i nie usuwa danych drugi raz", async ({ database, valkey }) => {
    const data = new AccountData(database);
    const receipts = new FakeReceipts(1);
    await data.prepare();
    const consumer = await run(database, valkey, onDeleted("cloud", data.delete, receipts), [deletionEvent()]);
    expect(await pending(valkey)).toBe(1);
    await delay(100);
    await consumer.recoverOnce();
    expect(data.calls).toBe(1);
    expect(receipts.deletions).toHaveLength(1);
    expect(await pending(valkey)).toBe(0);
    await consumer.close();
  });

  const exportEvent = (parts: string[]) =>
    buildEvent({
      type: "identity.account.export_requested",
      source: "nexus-identity/worker",
      subject: SUBJECT,
      data: { export_id: EXPORT_ID, deadline: "2026-10-06T21:15:04Z", required_parts: parts },
    });

  test("eksport wysyła część z nagłówkiem Repr-Digest", async ({ database, valkey }) => {
    const receipts = new FakeReceipts();
    const build = async (_tx: SqlExecutor, subject: string, exportId: string) => Buffer.from(`${subject}:${exportId}`);
    const consumer = await run(database, valkey, onExportRequested("cloud", build, receipts), [exportEvent(["mail", "cloud"])]);
    const archive = Buffer.from(`${SUBJECT}:${EXPORT_ID}`);
    const digest = `sha-256=:${createHash("sha256").update(archive).digest("base64")}:`;
    expect(receipts.parts).toEqual([[EXPORT_ID, "cloud", archive, digest]]);
    expect(reprDigest(archive)).toBe(digest);
    await consumer.close();
  });

  test("eksport bez udziału składnika nie buduje części", async ({ database, valkey }) => {
    const receipts = new FakeReceipts();
    const build = async (): Promise<Uint8Array> => {
      throw new Error("część nie powinna powstać");
    };
    const consumer = await run(database, valkey, onExportRequested("cloud", build, receipts), [exportEvent(["mail"])]);
    expect(receipts.parts).toEqual([]);
    expect(await pending(valkey)).toBe(0);
    await consumer.close();
  });
});

describe("cykl życia konta bez transakcji", () => {
  it.each([
    ["usunięcie", onDeleted("cloud", async () => ({}), new FakeReceipts())],
    ["eksport", onExportRequested("cloud", async () => new Uint8Array(), new FakeReceipts())],
  ])("%s wymaga transakcji bazy", async (_name, handler) => {
    await expect(handler(deletionEvent(), null)).rejects.toThrow(/transakcji/);
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
