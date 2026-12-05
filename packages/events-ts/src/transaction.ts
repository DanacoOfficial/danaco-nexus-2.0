// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/transaction.ts
// Responsibility:   Implements transaction.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { QueryResult, SqlExecutor } from "./sql.js";

export type AfterCommit = () => Promise<void>;

/**
 * Transakcja bazy składnika przekazywana handlerowi konsumenta: skutek i znacznik
 * `processed_events` zatwierdzają się razem. Wywołania z `afterCommit` (na przykład potwierdzenie
 * usunięcia) działają po `COMMIT`, a przed `XACK`.
 */
export class Transaction implements SqlExecutor {
  private readonly callbacks: AfterCommit[] = [];

  constructor(private readonly executor: SqlExecutor) {}

  query(text: string, values?: unknown[]): Promise<QueryResult> {
    return this.executor.query(text, values);
  }

  afterCommit(callback: AfterCommit): void {
    this.callbacks.push(callback);
  }

  async runAfterCommit(): Promise<void> {
    for (const callback of this.callbacks) await callback();
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
