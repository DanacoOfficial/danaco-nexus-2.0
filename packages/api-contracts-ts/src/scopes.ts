// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/scopes.ts
// Responsibility:   Implements scopes.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
export const TRANSITIONAL_ALIASES: Readonly<Record<string, string>> = {
  "nexus.sync": "nexus.one.sync",
  "nexus.browser_policy": "nexus.one.policy",
  "nexus.assistant": "nexus.agent",
};

export const internalScope = (serviceId: string): string => `nexus.${serviceId}.internal`;
export const audienceFor = (serviceId: string): string => `nexus-${serviceId}`;

/** `nexus.<id>` daje `.read` i `.write`, aliasy okresu przejściowego dają nowe nazwy. */
export function expandScopes(granted: Iterable<string>): ReadonlySet<string> {
  const expanded = new Set(granted);
  for (const scope of [...expanded]) {
    const parts = scope.split(".");
    if (parts.length === 2 && parts[0] === "nexus") {
      expanded.add(`${scope}.read`);
      expanded.add(`${scope}.write`);
    }
    const alias = TRANSITIONAL_ALIASES[scope];
    if (alias !== undefined) expanded.add(alias);
  }
  return expanded;
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
