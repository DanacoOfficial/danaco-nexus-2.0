// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { ProblemError } from "./problems.js";

export type DeprecationAudience = "internal" | "browser" | "native";
export const MINIMUM_DAYS: Record<DeprecationAudience, number> = { internal: 90, browser: 90, native: 180 };
const DAY_MS = 86_400_000;

export interface VersionLifecycle {
  deprecatedAt: Date;
  sunsetAt: Date;
  documentationUrl: string;
  audience: DeprecationAudience;
  successor?: string;
}

/** Sprawdza minimalny okres wycofania dla danych odbiorców (architektura-nexus.md, załącznik „Konwencje API”, sekcja „Wersjonowanie i wycofywanie”). */
export function assertLifecycle(lifecycle: VersionLifecycle): VersionLifecycle {
  const days = (lifecycle.sunsetAt.getTime() - lifecycle.deprecatedAt.getTime()) / DAY_MS;
  if (days < MINIMUM_DAYS[lifecycle.audience]) {
    throw new RangeError(
      `okres wycofania krótszy niż ${MINIMUM_DAYS[lifecycle.audience]} dni dla odbiorców ${lifecycle.audience}`,
    );
  }
  return lifecycle;
}

export const deprecationHeaders = (lifecycle: VersionLifecycle): Record<string, string> => ({
  Deprecation: `@${Math.floor(lifecycle.deprecatedAt.getTime() / 1000)}`,
  Sunset: lifecycle.sunsetAt.toUTCString(),
  Link: `<${lifecycle.documentationUrl}>; rel="deprecation"`,
});

export const isSunset = (lifecycle: VersionLifecycle, now: Date): boolean =>
  now.getTime() >= lifecycle.sunsetAt.getTime();

export const sunsetError = (lifecycle: VersionLifecycle): ProblemError =>
  new ProblemError(
    "wersja-wycofana",
    "Ta wersja API została wycofana. Użyj nowszej wersji.",
    lifecycle.successor === undefined ? {} : { successor: lifecycle.successor },
  );
