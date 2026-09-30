import { v7 } from 'uuid';

/** UUIDv7: globalnie unikalne (multi-region bez koordynacji) i uporządkowane w czasie (lokalność indeksów B-drzewa). */
export function newId(): string {
  return v7();
}
