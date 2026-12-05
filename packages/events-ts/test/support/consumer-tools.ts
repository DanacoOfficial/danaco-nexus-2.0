// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/test/support/consumer-tools.ts
// Responsibility:   Implements consumer-tools.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { Valkey } from "iovalkey";
import { Consumer, type ConsumerConfig, type Handler } from "../../src/consumer.js";
import { connect } from "../../src/connection.js";
import { Metrics } from "../../src/metrics.js";
import { OutboxRelay } from "../../src/relay.js";
import type { Envelope } from "../../src/envelope.js";
import { encodeForStream, encodeEnvelope } from "../../src/envelope.js";
import { FILE_GROUP } from "./samples.js";
import { publishToOutbox, type Database } from "./bus.js";
import type { ValkeyInstance } from "./valkey-instance.js";

export const FAST: Partial<ConsumerConfig> = { claimMinIdleMs: 50, blockMs: 200, claimIntervalMs: 100 };

/** Publikuje koperty przez outbox i przekaźnik, tak jak robi to składnik. */
export async function publish(database: Database, valkey: ValkeyInstance, envelopes: Envelope[]): Promise<void> {
  const relay = new OutboxRelay({ databaseUrl: database.url, settings: valkey.settings() });
  await publishToOutbox(database.pool, envelopes);
  await relay.publishPending();
  await relay.close();
}

export function makeConsumer(
  valkey: ValkeyInstance,
  handler: Handler,
  options: { database?: Database; metrics?: Metrics; config?: Partial<ConsumerConfig>; group?: string } = {},
): Consumer {
  return new Consumer({
    group: options.group ?? FILE_GROUP,
    handler,
    settings: valkey.settings(),
    ...(options.database ? { pool: options.database.pool } : {}),
    ...(options.metrics ? { metrics: options.metrics } : {}),
    config: options.config ?? FAST,
  });
}

/** Handler zapamiętujący identyfikatory; pierwsze `failTimes` wywołań kończy błędem. */
export class Recorder {
  readonly seen: string[] = [];
  calls = 0;

  constructor(private readonly failTimes = 0) {}

  readonly handle: Handler = async (envelope) => {
    this.calls += 1;
    if (this.calls <= this.failTimes) throw new Error("magazyn niedostępny");
    this.seen.push(String(envelope["id"]));
  };
}

export async function addRaw(client: Valkey, stream: string, envelope: Envelope | string): Promise<string> {
  const fields = encodeForStream(typeof envelope === "string" ? envelope : encodeEnvelope(envelope));
  return (await client.call("XADD", stream, "*", ...Object.entries(fields).flat())) as string;
}

export async function pendingCount(client: Valkey, stream: string, group: string): Promise<number> {
  return ((await client.call("XPENDING", stream, group)) as [number])[0];
}

export const rawClient = (valkey: ValkeyInstance): Valkey => connect(valkey.settings());

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
