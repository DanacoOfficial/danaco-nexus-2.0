// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/relay.ts
// Responsibility:   Implements relay.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/**
 * Przekaźnik `event_outbox` — Valkey Streams.
 *
 * Wiersze są brane partiami `FOR UPDATE SKIP LOCKED`, publikowane `XADD … MINID ~` i oznaczane
 * jako opublikowane w tej samej transakcji. Awaria po `XADD`, a przed `COMMIT` daje duplikat
 * w strumieniu, który odbiorca usuwa po `id` koperty (`processed_events`).
 */
import type { Valkey } from "iovalkey";
import pg from "pg";
import type { EventBusSettings } from "./config.js";
import { connect } from "./connection.js";
import { encodeForStream, type Envelope } from "./envelope.js";
import { defaultLogger, errorLabel, type Logger } from "./logger.js";
import type { Metrics } from "./metrics.js";
import { OUTBOX_CHANNEL, SCHEMA, checkSchema, type SqlExecutor } from "./sql.js";
import { RETENTION_SECONDS } from "./streams.js";
import { Stopper, Wake } from "./timing.js";
import { run } from "./valkey-reply.js";

export const BATCH_SIZE = 100;
export const IDLE_WAKE_MS = 1_000;
export const BACKOFF_START_MS = 1_000;
export const BACKOFF_MAX_MS = 30_000;
export const CLEANUP_INTERVAL_MS = 3_600_000;

/** Ponawianie 1, 2, 4 … do 30 s. */
export function nextBackoff(currentMs: number): number {
  return Math.min(currentMs * 2, BACKOFF_MAX_MS);
}

interface PendingRow {
  id: string;
  stream: string;
  envelope: Envelope;
}

export interface OutboxRelayOptions {
  databaseUrl: string;
  settings: EventBusSettings;
  metrics?: Metrics;
  batchSize?: number;
  schema?: string;
  logger?: Logger;
}

export class OutboxRelay {
  private readonly pool: pg.Pool;
  private readonly valkey: Valkey;
  private readonly wake = new Wake();
  private readonly stopper = new Stopper();
  private readonly table: string;
  private readonly batchSize: number;
  private readonly logger: Logger;
  private readonly metrics: Metrics | undefined;

  constructor(private readonly options: OutboxRelayOptions) {
    this.pool = new pg.Pool({ connectionString: options.databaseUrl });
    this.pool.on("error", (error) => this.logger.warn(`połączenie z bazą przerwane: ${errorLabel(error)}`));
    this.valkey = connect(options.settings);
    this.table = `${checkSchema(options.schema ?? SCHEMA)}.event_outbox`;
    this.batchSize = options.batchSize ?? BATCH_SIZE;
    this.logger = options.logger ?? defaultLogger;
    this.metrics = options.metrics;
  }

  async close(): Promise<void> {
    this.stop();
    this.valkey.disconnect();
    await this.pool.end();
  }

  stop(): void {
    this.stopper.stop();
    this.wake.notify();
  }

  async run(): Promise<void> {
    const listener = this.listen();
    const cleanup = this.cleanPeriodically();
    let backoff = BACKOFF_START_MS;
    try {
      while (!this.stopper.stopped) {
        try {
          const published = await this.publishPending();
          backoff = BACKOFF_START_MS;
          if (published === 0) await this.wake.wait(IDLE_WAKE_MS, this.stopper);
        } catch (error) {
          this.logger.warn(`publikacja nieudana: ${errorLabel(error)}; ponowienie za ${backoff / 1000} s`);
          await this.stopper.sleep(backoff);
          backoff = nextBackoff(backoff);
        }
      }
    } finally {
      this.stopper.stop();
      await Promise.all([listener, cleanup]);
    }
  }

  /** Budzi pętlę po `pg_notify`; po zerwaniu połączenia próbuje ponownie, a w tym czasie
   * pętlę budzi i tak sekundowy zegar. */
  private async listen(): Promise<void> {
    while (!this.stopper.stopped) {
      const client = new pg.Client({ connectionString: this.options.databaseUrl });
      const ended = new Promise<void>((resolve) => {
        client.on("error", () => resolve());
        client.on("end", () => resolve());
      });
      client.on("notification", () => this.wake.notify());
      try {
        await client.connect();
        await client.query(`LISTEN ${OUTBOX_CHANNEL}`);
        await Promise.race([ended, this.stopper.promise]);
      } catch (error) {
        this.logger.warn(`nasłuch pg_notify przerwany: ${errorLabel(error)}`);
      } finally {
        client.removeAllListeners();
        client.on("error", () => undefined);
        await client.end().catch(() => undefined);
      }
      await this.stopper.sleep(BACKOFF_START_MS);
    }
  }

  /** Jedna partia: zwraca liczbę opublikowanych wierszy; błąd Valkey rzucany po zapisie prób. */
  async publishPending(): Promise<number> {
    const client = await this.pool.connect();
    let failure: unknown;
    let published = 0;
    try {
      await client.query("BEGIN");
      const rows = await this.lockBatch(client);
      if (rows.length > 0) {
        const results = await this.xaddAll(rows);
        await this.storeResults(client, rows, results);
        failure = results.find((r) => r instanceof Error);
        published = results.filter((r) => !(r instanceof Error)).length;
      }
      await this.recordOldest(client);
      await client.query("COMMIT");
    } catch (error) {
      await client.query("ROLLBACK").catch(() => undefined);
      throw error;
    } finally {
      client.release();
    }
    if (failure !== undefined) throw failure;
    return published;
  }

  private async lockBatch(client: SqlExecutor): Promise<PendingRow[]> {
    const result = await client.query(
      `SELECT id, stream, envelope FROM ${this.table}
        WHERE published_at IS NULL ORDER BY created_at, id LIMIT $1 FOR UPDATE SKIP LOCKED`,
      [this.batchSize],
    );
    return result.rows as unknown as PendingRow[];
  }

  private async xaddAll(rows: PendingRow[]): Promise<(Error | string)[]> {
    const minid = `${Math.trunc((Date.now() / 1000 - RETENTION_SECONDS) * 1000)}-0`;
    try {
      const pipeline = this.valkey.pipeline();
      for (const row of rows) {
        const [field, value] = Object.entries(encodeForStream(row.envelope))[0] as [string, string];
        pipeline.call("XADD", row.stream, "MINID", "~", minid, "*", field, value);
      }
      const replies = (await pipeline.exec()) ?? [];
      return replies.map(([error, id]) => (error ?? String(id)) as Error | string);
    } catch (error) {
      return rows.map(() => (error instanceof Error ? error : new Error(String(error))));
    }
  }

  private async storeResults(client: SqlExecutor, rows: PendingRow[], results: (Error | string)[]): Promise<void> {
    for (const [index, row] of rows.entries()) {
      const result = results[index];
      if (result instanceof Error) {
        await client.query(
          `UPDATE ${this.table} SET attempts = attempts + 1, last_error = $2 WHERE id = $1`,
          [row.id, errorLabel(result)],
        );
        continue;
      }
      await client.query(`UPDATE ${this.table} SET published_at = now(), last_error = NULL WHERE id = $1`, [row.id]);
      this.metrics?.incPublished(row.envelope.type);
    }
  }

  private async recordOldest(client: SqlExecutor): Promise<void> {
    if (this.metrics) this.metrics.setOutboxOldest(await oldestPendingSeconds(client, this.table));
  }

  async deletePublished(olderThanSeconds = RETENTION_SECONDS): Promise<number> {
    const result = await this.pool.query(
      `DELETE FROM ${this.table} WHERE published_at < now() - make_interval(secs => $1)`,
      [olderThanSeconds],
    );
    return result.rowCount ?? 0;
  }

  private async cleanPeriodically(): Promise<void> {
    while (!this.stopper.stopped) {
      try {
        await this.deletePublished();
      } catch (error) {
        this.logger.warn(`sprzątanie outboksu nieudane: ${errorLabel(error)}`);
      }
      await this.stopper.sleep(CLEANUP_INTERVAL_MS);
    }
  }
}

/** Wiek najstarszego nieopublikowanego wiersza w sekundach; 0, gdy outbox jest pusty. */
export async function oldestPendingSeconds(client: SqlExecutor, table = `${SCHEMA}.event_outbox`): Promise<number> {
  const result = await client.query(
    `SELECT coalesce(extract(epoch FROM now() - min(created_at)), 0)::float8 AS age
       FROM ${table} WHERE published_at IS NULL`,
  );
  return Number(result.rows[0]?.["age"] ?? 0);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
