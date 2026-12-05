// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/outbox.test.ts
// Responsibility:   Implements outbox.test.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { describe, expect } from "vitest";
import { Outbox } from "../src/outbox.js";
import { accountLifecycleDowngradeSql } from "../src/sql.js";
import { publishToOutbox, servicesAvailable, test } from "./support/bus.js";
import { fileEvent } from "./support/samples.js";

describe.skipIf(!servicesAvailable)("outbox", () => {
  test("wiersz trafia do outboksu ze strumieniem środowiska", async ({ database }) => {
    const envelope = fileEvent();
    await publishToOutbox(database.pool, [envelope], "przedsionek");
    const { rows } = await database.pool.query("SELECT * FROM app.event_outbox");
    expect(rows).toHaveLength(1);
    expect(rows[0].id).toBe(envelope["id"]);
    expect(rows[0].stream).toBe("staging:nexus:events:cloud");
    expect(rows[0].envelope).toEqual(envelope);
    expect([rows[0].attempts, rows[0].published_at]).toEqual([0, null]);
  });

  test("wycofanie transakcji nie zostawia wiersza", async ({ database }) => {
    const client = await database.pool.connect();
    await client.query("BEGIN");
    await new Outbox("produkcja").add(client, fileEvent());
    await client.query("ROLLBACK");
    client.release();
    expect((await database.pool.query("SELECT 1 FROM app.event_outbox")).rowCount).toBe(0);
  });

  test("powtórne dodanie tej samej koperty nie dubluje wiersza", async ({ database }) => {
    const envelope = fileEvent();
    await publishToOutbox(database.pool, [envelope, envelope]);
    expect((await database.pool.query("SELECT 1 FROM app.event_outbox")).rowCount).toBe(1);
  });

  test("migracja cyklu życia konta ma odwrotność", async ({ database }) => {
    await database.pool.query(accountLifecycleDowngradeSql());
    const { rows } = await database.pool.query("SELECT to_regclass('app.account_lifecycle_runs') AS name");
    expect(rows[0].name).toBeNull();
  });
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
