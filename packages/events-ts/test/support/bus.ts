// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/support/bus.ts
// Responsibility:   Implements bus.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { randomBytes } from "node:crypto";
import pg from "pg";
import { inject, test as base } from "vitest";
import { VALKEY_SERVER, ValkeyInstance } from "./valkey-instance.js";
import { createDatabase, INITDB, PG_CTL } from "./postgres-cluster.js";
import type { Envelope } from "../../src/envelope.js";
import { Outbox } from "../../src/outbox.js";

export const servicesAvailable = VALKEY_SERVER !== "" && INITDB !== "" && PG_CTL !== "";

export interface Database {
  url: string;
  pool: pg.Pool;
}

/** Fixtury: świeży Valkey i świeża baza ze schematem szyny dla każdego testu. */
export const test = base.extend<{ valkey: ValkeyInstance; database: Database }>({
  valkey: async ({}, use) => {
    const instance = await ValkeyInstance.start();
    await use(instance);
    await instance.dispose();
  },
  database: async ({}, use) => {
    const cluster = inject("postgresCluster");
    if (cluster === null) throw new Error("brak klastra PostgreSQL");
    const url = await createDatabase(cluster, `t${randomBytes(6).toString("hex")}`);
    const pool = new pg.Pool({ connectionString: url });
    await use({ url, pool });
    await pool.end();
  },
});

export async function publishToOutbox(pool: pg.Pool, envelopes: Envelope[], environment = "produkcja"): Promise<void> {
  const outbox = new Outbox(environment);
  const client = await pool.connect();
  try {
    await client.query("BEGIN");
    for (const envelope of envelopes) await outbox.add(client, envelope);
    await client.query("COMMIT");
  } finally {
    client.release();
  }
}

export async function waitFor(
  condition: () => Promise<boolean> | boolean,
  timeoutMs = 10_000,
  intervalMs = 50,
): Promise<void> {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (await condition()) return;
    await new Promise((resolve) => setTimeout(resolve, intervalMs));
  }
  throw new Error(`warunek niespełniony w ${timeoutMs / 1000} s`);
}

export const delay = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms));

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
