import type { Database } from '../database/database.module.js';
import type { syncAccounts, syncEntities } from '../database/schema.js';

export type Transaction = Parameters<Parameters<Database['transaction']>[0]>[0];
export type EntityRow = typeof syncEntities.$inferSelect;
export type AccountRow = typeof syncAccounts.$inferSelect;

/** Licznik wersji konta rośnie przy każdej zmianie encji w ramach jednej transakcji. */
export interface VersionState {
  version: number;
}
