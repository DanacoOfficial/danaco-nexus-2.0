// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/events-ts/src/logger.ts
// Responsibility:   Implements logger.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
/** Dziennik biblioteki: komunikaty bez treści danych, wyłącznie klasy błędów i identyfikatory. */
export interface Logger {
  warn(message: string): void;
  error(message: string): void;
}

export const defaultLogger: Logger = {
  warn: (message) => console.warn(`nexus-events: ${message}`),
  error: (message) => console.error(`nexus-events: ${message}`),
};

export function errorLabel(error: unknown): string {
  return error instanceof Error ? error.constructor.name : typeof error;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
