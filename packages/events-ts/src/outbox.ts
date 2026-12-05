// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/outbox.ts
// Responsibility:   Implements outbox.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { type Envelope } from "./envelope.js";
import { defaultRegistry, type EventRegistry } from "./registry.js";
import { OUTBOX_CHANNEL, SCHEMA, checkSchema, type SqlExecutor } from "./sql.js";
import { streamName } from "./streams.js";

/** Klasa zapisuje zdarzenie w transakcji składnika (`event_outbox`) i budzi przekaźnik. */
export class Outbox {
  private readonly insertSql: string;

  constructor(
    private readonly environment: string,
    private readonly registry: EventRegistry = defaultRegistry(),
    schema: string = SCHEMA,
  ) {
    this.insertSql = `INSERT INTO ${checkSchema(schema)}.event_outbox (id, stream, envelope)
      VALUES ($1, $2, $3::jsonb) ON CONFLICT (id) DO NOTHING`;
  }

  streamFor(eventType: string): string {
    return streamName(this.environment, this.registry.eventType(eventType).owner);
  }

  /**
   * Dopisuje wiersz w transakcji klienta; `pg_notify` budzi przekaźnik po `COMMIT`.
   *
   * Ponowne dodanie koperty o tym samym `id` jest pomijane, więc powtórzenie operacji
   * składnika nie podwaja zdarzenia.
   */
  async add(tx: SqlExecutor, envelope: Envelope): Promise<void> {
    await tx.query(this.insertSql, [envelope["id"], this.streamFor(envelope.type), JSON.stringify(envelope)]);
    await tx.query("SELECT pg_notify($1, '')", [OUTBOX_CHANNEL]);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
