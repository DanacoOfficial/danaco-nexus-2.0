// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/design-shell/src/core/urls.ts
// Responsibility:   Implements urls.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Adresy przyjmowane od BFF: wyłącznie `https:` albo ścieżka tego samego pochodzenia. */

export interface UrlPolicy {
  /** Środowisko `dev`: dopuszcza także `http://localhost`. */
  allowLocalhost?: boolean;
}

function parse(value: string): URL | null {
  try {
    return new URL(value);
  } catch {
    return null;
  }
}

/** Czy `value` to bezpieczny adres bezwzględny (`https:`; w `dev` także `http://localhost`). */
export function isSafeAbsoluteUrl(value: unknown, policy: UrlPolicy = {}): value is string {
  if (typeof value !== "string") return false;
  const url = parse(value);
  if (url === null) return false;
  if (url.protocol === "https:") return true;
  return policy.allowLocalhost === true && url.protocol === "http:" && url.hostname === "localhost";
}

/** Funkcja sprawdza, czy wartość jest ścieżką tego samego pochodzenia (`/…`, bez `//` i znaków sterujących). */
export function isSameOriginPath(value: unknown): value is string {
  return typeof value === "string" && /^\/(?![/\\])\S*$/u.test(value);
}

/** Funkcja zwraca adres do nawigacji: bezpieczny bezwzględny albo ścieżkę względną; w innym razie `null`. */
export function safeNavigationUrl(value: unknown, policy: UrlPolicy = {}): string | null {
  if (isSafeAbsoluteUrl(value, policy) || isSameOriginPath(value)) return value;
  return null;
}

/** Dopisuje lub zastępuje parametr zapytania, zachowując pozostałe parametry i adres względny. */
export function withQueryParam(target: string, name: string, value: string): string {
  const base = "https://placeholder.invalid";
  const url = new URL(target, base);
  url.searchParams.set(name, value);
  const relative = !/^[a-z][a-z0-9+.-]*:/iu.test(target);
  return relative ? `${url.pathname}${url.search}${url.hash}` : url.toString();
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
