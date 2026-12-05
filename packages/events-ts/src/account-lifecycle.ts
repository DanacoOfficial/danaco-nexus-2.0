// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/account-lifecycle.ts
// Responsibility:   Implements account-lifecycle.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/**
 * Cykl życia konta na szynie: usunięcie (`identity.account.deleted`) i eksport danych
 * (`identity.account.export_requested`) z potwierdzeniem w `nexus-identity`.
 *
 * Moduł dostarcza handlery dla `Consumer` grupy `<id>.events`. Usunięcie jest idempotentne po
 * `deletion_id` (tabela `account_lifecycle_runs` składnika): ponowna publikacja z nowym `id`
 * koperty nie usuwa danych drugi raz, a jedynie powtarza potwierdzenie.
 */
import { createHash } from "node:crypto";
import type { Handler } from "./consumer.js";
import type { Envelope } from "./envelope.js";
import { SCHEMA, checkSchema, type SqlExecutor } from "./sql.js";
import type { Transaction } from "./transaction.js";

export const DELETED = "identity.account.deleted";
export const EXPORT_REQUESTED = "identity.account.export_requested";
export const DELETION_RESULT = "deleted";

export type Counts = Record<string, number>;
export type DeletionHandler = (tx: SqlExecutor, subject: string) => Promise<Counts>;
export type ExportBuilder = (tx: SqlExecutor, subject: string, exportId: string) => Promise<Uint8Array>;

/** Interfejs opisuje klienta tras wewnętrznych `nexus-identity` (token usługi, `Idempotency-Key`). */
export interface IdentityReceipts {
  sendDeletionReceipt(
    subject: string,
    component: string,
    deletionId: string,
    result: string,
    counts: Counts,
  ): Promise<void>;
  sendExportPart(exportId: string, component: string, archive: Uint8Array, digest: string): Promise<void>;
}

/** Funkcja zwraca nagłówek `Repr-Digest` (RFC 9530) dla części eksportu. */
export function reprDigest(archive: Uint8Array): string {
  return `sha-256=:${createHash("sha256").update(archive).digest("base64")}:`;
}

function requireTransaction(tx: Transaction | null): Transaction {
  if (tx === null) throw new Error("cykl życia konta wymaga transakcji bazy składnika");
  return tx;
}

interface Payload {
  data: Record<string, unknown>;
  subject: string;
}

function payload(envelope: Envelope): Payload {
  return { data: envelope.data as Record<string, unknown>, subject: String(envelope["subject"]) };
}

/**
 * Handler `identity.account.deleted`: usuwa dane konta i potwierdza po trwałym skutku.
 *
 * `deleteAccountData(tx, sub)` zwraca liczby usuniętych obiektów (`counts`); dla konta
 * nieznanego składnikowi ma zwrócić zera po własnym sprawdzeniu braku danych. Potwierdzenie
 * wychodzi po `COMMIT`, a błąd magazynu (wyjątek) oznacza brak potwierdzenia i brak `XACK`.
 */
export function onDeleted(
  component: string,
  deleteAccountData: DeletionHandler,
  receipts: IdentityReceipts,
  schema: string = SCHEMA,
): Handler {
  const runs = `${checkSchema(schema)}.account_lifecycle_runs`;
  return async (envelope, maybeTx) => {
    const tx = requireTransaction(maybeTx);
    const { data, subject } = payload(envelope);
    const deletionId = String(data["deletion_id"]);
    const recorded = await tx.query(`SELECT counts FROM ${runs} WHERE deletion_id = $1 FOR UPDATE`, [deletionId]);
    let counts = recorded.rows[0]?.["counts"] as Counts | undefined;
    if (counts === undefined) {
      counts = await deleteAccountData(tx, subject);
      await tx.query(
        `INSERT INTO ${runs} (deletion_id, subject, status, counts) VALUES ($1, $2, 'deleted', $3::jsonb)`,
        [deletionId, subject, JSON.stringify(counts)],
      );
    }
    const confirmed = counts;
    tx.afterCommit(async () => {
      await receipts.sendDeletionReceipt(subject, component, deletionId, DELETION_RESULT, confirmed);
      await tx.query(`UPDATE ${runs} SET status = 'receipt_sent' WHERE deletion_id = $1`, [deletionId]);
    });
  };
}

/**
 * Handler `identity.account.export_requested`: część powstaje tylko dla składnika
 * z `required_parts`; składnik bez danych zwraca archiwum z samym `manifest.json`.
 */
export function onExportRequested(component: string, buildPart: ExportBuilder, receipts: IdentityReceipts): Handler {
  return async (envelope, maybeTx) => {
    const tx = requireTransaction(maybeTx);
    const { data, subject } = payload(envelope);
    if (!(data["required_parts"] as string[]).includes(component)) return;
    const exportId = String(data["export_id"]);
    const archive = await buildPart(tx, subject, exportId);
    tx.afterCommit(() => receipts.sendExportPart(exportId, component, archive, reprDigest(archive)));
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
