// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/cache.ts
// Responsibility:   Implements cache.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { PlanId, ShellApp, ShellCache, ShellContext } from "./types.ts";

export const DEFAULT_CACHE_KEY = "nexus-shell-v1";

/** Dane starsze niż doba nie są pokazywane nawet bez połączenia. */
export const CACHE_MAX_AGE_MS = 24 * 60 * 60 * 1000;

export type CacheStorage = Pick<Storage, "getItem" | "setItem" | "removeItem">;

/** Magazyn przeglądarki albo `null`, gdy dostęp jest zablokowany (tryb prywatny, polityka witryny). */
export function browserStorage(): CacheStorage | null {
  try {
    return globalThis.localStorage;
  } catch {
    return null;
  }
}

/** Z kontekstu zostaje tylko to, co pozwala narysować pasek bez sieci; bez e-maila i awatara. */
export function cacheFromContext(context: ShellContext, now: number): ShellCache {
  return {
    version: 1,
    fetchedAt: now,
    registry_version: context.registry_version,
    apps: context.apps,
    user: { name: context.user.name, initials: context.user.initials },
    plan: context.plan,
    services: context.services,
  };
}

function isPlan(value: unknown): value is PlanId {
  return value === "free" || value === "standard" || value === "premium";
}

function isCache(value: unknown): value is ShellCache {
  if (typeof value !== "object" || value === null) return false;
  const record = value as Record<string, unknown>;
  const user = record["user"] as Record<string, unknown> | null | undefined;
  return (
    record["version"] === 1 &&
    typeof record["fetchedAt"] === "number" &&
    Array.isArray(record["apps"]) &&
    Array.isArray(record["services"]) &&
    isPlan(record["plan"]) &&
    typeof user?.["name"] === "string" &&
    typeof user["initials"] === "string"
  );
}

export function writeCache(
  storage: CacheStorage | null,
  key: string,
  context: ShellContext,
  now: number,
): void {
  try {
    storage?.setItem(key, JSON.stringify(cacheFromContext(context, now)));
  } catch {
    // Pełny lub zablokowany magazyn tylko wyłącza pracę bez sieci; pasek działa dalej.
  }
}

export function clearCache(storage: CacheStorage | null, key: string): void {
  try {
    storage?.removeItem(key);
  } catch {
    // Brak dostępu do magazynu oznacza, że nic tam nie zapisano.
  }
}

/** Odczyt z kontrolą ważności; uszkodzony albo przeterminowany wpis jest usuwany. */
export function readCache(
  storage: CacheStorage | null,
  key: string,
  now: number,
): ShellCache | null {
  let raw: string | null;
  try {
    raw = storage?.getItem(key) ?? null;
  } catch {
    return null;
  }
  if (raw === null) return null;
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    clearCache(storage, key);
    return null;
  }
  if (!isCache(parsed) || now - parsed.fetchedAt > CACHE_MAX_AGE_MS || parsed.fetchedAt > now) {
    clearCache(storage, key);
    return null;
  }
  return parsed;
}

export function cachedApps(cache: ShellCache | null): ShellApp[] {
  return cache?.apps ?? [];
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
