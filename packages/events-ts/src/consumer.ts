// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/consumer.ts
// Responsibility:   Implements consumer.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/**
 * Konsument grupy Valkey Streams: skutek z idempotencją, `XACK` po trwałym skutku, przejmowanie
 * wpisów porzuconych (`XAUTOCLAIM`) i strumień martwych wpisów po 10 nieudanych dostarczeniach.
 */
import type { Valkey } from "iovalkey";
import type pg from "pg";
import { consumerName, type EventBusSettings } from "./config.js";
import { connect } from "./connection.js";
import { ENVELOPE_FIELD, InvalidEnvelopeError, parseEnvelope, type Envelope } from "./envelope.js";
import { defaultLogger, errorLabel, type Logger } from "./logger.js";
import type { Metrics } from "./metrics.js";
import { refreshGroupMetrics } from "./monitoring.js";
import { defaultRegistry, type EventRegistry } from "./registry.js";
import { SCHEMA, checkSchema } from "./sql.js";
import { DEDUP_TTL_SECONDS, deadStreamName, dedupKey, streamName } from "./streams.js";
import { Stopper } from "./timing.js";
import { Transaction } from "./transaction.js";
import { isError, run, toBatches, toEntries, type StreamEntry, type StreamFields } from "./valkey-reply.js";

export const DEAD_RETENTION_SECONDS = 30 * 24 * 3600;
const RECONNECT_START_MS = 1_000;
const RECONNECT_MAX_MS = 30_000;
const READ_MARGIN_MS = 10_000;
const DEDUP_STARTED = "started";
const DEDUP_DONE = "done";

export type Handler = (envelope: Envelope, tx: Transaction | null) => Promise<void>;

export interface ConsumerConfig {
  maxDeliveries: number;
  claimMinIdleMs: number;
  /** Wpis bezczynny 60 s jest przejmowany przy najbliższym przebiegu; odstęp 20 s daje najwyżej 80 s. */
  claimIntervalMs: number;
  metricsIntervalMs: number;
  batchSize: number;
  blockMs: number;
}

export const DEFAULT_CONFIG: ConsumerConfig = {
  maxDeliveries: 10,
  claimMinIdleMs: 60_000,
  claimIntervalMs: 20_000,
  metricsIntervalMs: 15_000,
  batchSize: 100,
  blockMs: 5_000,
};

export interface ConsumerOptions {
  group: string;
  handler: Handler;
  settings: EventBusSettings;
  /** Pole zawiera pulę bazy składnika: skutek i `processed_events` zapisują się w jednej transakcji; bez puli
  /** deduplikacja działa kluczem Valkey. */
  pool?: pg.Pool;
  streams?: readonly string[];
  metrics?: Metrics;
  registry?: EventRegistry;
  config?: Partial<ConsumerConfig>;
  schema?: string;
  logger?: Logger;
}

function utcNow(): string {
  return new Date().toISOString().replace(/\.\d{3}Z$/, "Z");
}

export class Consumer {
  readonly group: string;
  readonly streams: readonly string[];
  private readonly deadStream: string;
  private readonly config: ConsumerConfig;
  private readonly registry: EventRegistry;
  private readonly logger: Logger;
  private readonly processedTable: string;
  private readonly commands: Valkey;
  private readonly reader: Valkey;
  private readonly name = consumerName();
  private readonly stopper = new Stopper();

  constructor(private readonly options: ConsumerOptions) {
    this.group = options.group;
    this.registry = options.registry ?? defaultRegistry();
    this.config = { ...DEFAULT_CONFIG, ...options.config };
    this.logger = options.logger ?? defaultLogger;
    this.processedTable = `${checkSchema(options.schema ?? SCHEMA)}.processed_events`;
    const owners = options.streams ?? this.registry.streamsOfGroup(options.group);
    this.streams = owners.map((owner) => streamName(options.settings.environment, owner));
    this.deadStream = deadStreamName(options.settings.environment, options.group);
    this.commands = connect(options.settings);
    this.reader = connect(options.settings, this.config.blockMs + READ_MARGIN_MS);
  }

  async close(): Promise<void> {
    this.stop();
    this.commands.disconnect();
    this.reader.disconnect();
  }

  stop(): void {
    this.stopper.stop();
  }

  async ensureGroups(): Promise<void> {
    for (const stream of this.streams) {
      try {
        await run(this.commands, "XGROUP", "CREATE", stream, this.group, "0", "MKSTREAM");
      } catch (error) {
        if (!isError(error, "BUSYGROUP")) throw error;
      }
    }
  }

  async run(): Promise<void> {
    await this.ensureGroups();
    const background = [
      this.repeat(() => this.recoverOnce(), this.config.claimIntervalMs, "przejmowanie wpisów"),
      this.repeat(() => this.refreshMetrics(), this.config.metricsIntervalMs, "odświeżenie metryk"),
    ];
    let backoff = RECONNECT_START_MS;
    try {
      while (!this.stopper.stopped) {
        try {
          await this.readOnce();
          backoff = RECONNECT_START_MS;
        } catch (error) {
          if (this.stopper.stopped) break;
          this.logger.warn(`odczyt szyny nieudany: ${errorLabel(error)}`);
          await this.stopper.sleep(backoff);
          backoff = Math.min(backoff * 2, RECONNECT_MAX_MS);
        }
      }
    } finally {
      this.stopper.stop();
      await Promise.all(background);
    }
  }

  /** Jedno wywołanie `XREADGROUP` na wszystkich strumieniach; zwraca liczbę wpisów. */
  async readOnce(): Promise<number> {
    let reply: unknown;
    try {
      reply = await run(
        this.reader,
        "XREADGROUP", "GROUP", this.group, this.name,
        "COUNT", this.config.batchSize,
        "BLOCK", this.config.blockMs,
        "STREAMS", ...this.streams, ...this.streams.map(() => ">"),
      );
    } catch (error) {
      if (!isError(error, "NOGROUP")) throw error;
      await this.ensureGroups();
      return 0;
    }
    let handled = 0;
    for (const { stream, entries } of toBatches(reply)) {
      for (const entry of entries) {
        await this.handleEntry(stream, entry.id, entry.fields);
        handled += 1;
      }
    }
    return handled;
  }

  /** Przejmuje wpisy bezczynne dłużej niż `claimMinIdleMs` i przetwarza je ponownie. */
  async recoverOnce(): Promise<number> {
    let recovered = 0;
    for (const stream of this.streams) {
      let cursor = "0-0";
      do {
        const reply = (await run(
          this.commands,
          "XAUTOCLAIM", stream, this.group, this.name,
          this.config.claimMinIdleMs, cursor, "COUNT", this.config.batchSize,
        )) as [string, unknown[], string[]?];
        cursor = String(reply[0]);
        const deleted = reply[2] ?? [];
        if (deleted.length > 0) await run(this.commands, "XACK", stream, this.group, ...deleted);
        const entries: StreamEntry[] = toEntries((reply[1] ?? []).filter((raw) => raw !== null));
        for (const entry of entries) {
          await this.handleEntry(stream, entry.id, entry.fields);
          recovered += 1;
        }
      } while (cursor !== "0-0");
    }
    return recovered;
  }

  private async repeat(task: () => Promise<unknown>, intervalMs: number, label: string): Promise<void> {
    while (!this.stopper.stopped) {
      try {
        await task();
      } catch (error) {
        this.logger.warn(`${label} nieudane: ${errorLabel(error)}`);
      }
      await this.stopper.sleep(intervalMs);
    }
  }

  async refreshMetrics(): Promise<void> {
    if (this.options.metrics) {
      await refreshGroupMetrics(this.commands, this.options.metrics, this.group, this.streams);
    }
  }

  private async handleEntry(stream: string, entryId: string, fields: StreamFields): Promise<void> {
    const raw = fields[ENVELOPE_FIELD] ?? "";
    let envelope: Envelope;
    try {
      envelope = parseEnvelope(raw);
    } catch (error) {
      if (!(error instanceof InvalidEnvelopeError)) throw error;
      this.logger.error(`niepoprawna koperta ${entryId} w ${stream}: ${error.message}`);
      await this.deadLetter(stream, entryId, raw, "InvalidEnvelopeError");
      return;
    }
    this.noteVersion(envelope);
    try {
      await this.apply(envelope);
    } catch (error) {
      this.logger.warn(`obsługa ${String(envelope["id"])} nieudana: ${errorLabel(error)}`);
      await this.afterFailure(stream, entryId, raw, error);
      return;
    }
    await run(this.commands, "XACK", stream, this.group, entryId);
  }

  private noteVersion(envelope: Envelope): void {
    const known = this.registry.types.get(envelope.type);
    if (known && envelope.data_version > known.dataVersion) this.options.metrics?.incUnknownVersion(envelope.type);
  }

  private async apply(envelope: Envelope): Promise<void> {
    if (this.options.pool) await this.applyInTransaction(this.options.pool, envelope);
    else await this.applyWithDedupKey(envelope);
    this.options.metrics?.incConsumed(this.group, envelope.type);
  }

  private async applyInTransaction(pool: pg.Pool, envelope: Envelope): Promise<void> {
    const client = await pool.connect();
    const tx = new Transaction(client);
    try {
      await client.query("BEGIN");
      try {
        const inserted = await client.query(
          `INSERT INTO ${this.processedTable} (group_name, event_id) VALUES ($1, $2)
             ON CONFLICT DO NOTHING RETURNING event_id`,
          [this.group, envelope["id"]],
        );
        if (inserted.rows.length > 0) await this.options.handler(envelope, tx);
        await client.query("COMMIT");
        if (inserted.rows.length === 0) return;
      } catch (error) {
        await client.query("ROLLBACK").catch(() => undefined);
        throw error;
      }
      await this.runAfterCommit(pool, tx, envelope);
    } finally {
      client.release();
    }
  }

  /** Metoda wykonuje wywołania po `COMMIT` (na przykład potwierdzenie usunięcia). Gdy któreś zawiedzie, znacznik
   * `processed_events` jest cofany, żeby ponowne dostarczenie wykonało je jeszcze raz. */
  private async runAfterCommit(pool: pg.Pool, tx: Transaction, envelope: Envelope): Promise<void> {
    try {
      await tx.runAfterCommit();
    } catch (error) {
      await pool.query(`DELETE FROM ${this.processedTable} WHERE group_name = $1 AND event_id = $2`, [
        this.group,
        envelope["id"],
      ]);
      throw error;
    }
  }

  private async applyWithDedupKey(envelope: Envelope): Promise<void> {
    const key = dedupKey(this.options.settings.environment, this.group, String(envelope["id"]));
    const previous = await run(this.commands, "SET", key, DEDUP_STARTED, "NX", "EX", DEDUP_TTL_SECONDS, "GET");
    if (previous === DEDUP_DONE) return;
    await this.options.handler(envelope, null);
    await run(this.commands, "SET", key, DEDUP_DONE, "EX", DEDUP_TTL_SECONDS);
  }

  private async afterFailure(stream: string, entryId: string, raw: string, error: unknown): Promise<void> {
    if ((await this.deliveries(stream, entryId)) >= this.config.maxDeliveries) {
      await this.deadLetter(stream, entryId, raw, errorLabel(error));
    }
  }

  private async deliveries(stream: string, entryId: string): Promise<number> {
    const rows = (await run(this.commands, "XPENDING", stream, this.group, entryId, entryId, 1)) as [
      string,
      string,
      number,
      number,
    ][];
    return rows.length > 0 ? Number((rows[0] as [string, string, number, number])[3]) : 0;
  }

  private async deadLetter(stream: string, entryId: string, raw: string, error: string): Promise<void> {
    const minid = `${Math.trunc((Date.now() / 1000 - DEAD_RETENTION_SECONDS) * 1000)}-0`;
    await run(
      this.commands,
      "XADD", this.deadStream, "MINID", "~", minid, "*",
      "envelope", raw, "error", error, "group", this.group, "failed_at", utcNow(),
    );
    await run(this.commands, "XACK", stream, this.group, entryId);
    this.options.metrics?.incDead(this.group);
    this.logger.error(`wpis ${entryId} grupy ${this.group} przeniesiony do strumienia martwych`);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
