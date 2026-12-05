// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/request-id.ts
// Responsibility:   Implements request-id.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { randomUUID } from "node:crypto";

export const REQUEST_ID_HEADER = "X-Request-Id";
const PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

export const newRequestId = (): string => randomUUID();

export const isValidRequestId = (value: unknown): value is string =>
  typeof value === "string" && PATTERN.test(value);

/** Zwraca identyfikator z żądania albo nadaje nowy, gdy brak go lub jest niepoprawny. */
export function resolveRequestId(headers: Record<string, string | undefined>): string {
  const name = Object.keys(headers).find((key) => key.toLowerCase() === REQUEST_ID_HEADER.toLowerCase());
  const candidate = name === undefined ? undefined : headers[name]?.trim().toLowerCase();
  return isValidRequestId(candidate) ? candidate : newRequestId();
}

export const responseHeaders = (requestId: string): Record<string, string> => ({
  [REQUEST_ID_HEADER]: requestId,
});

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
