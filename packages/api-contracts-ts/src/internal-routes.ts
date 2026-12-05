// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/internal-routes.ts
// Responsibility:   Implements internal-routes.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { ProblemError } from "./problems.js";

export const CLIENTS_EXTENSION = "x-nexus-clients";
const INTERNAL_PATH = /^\/api\/[a-z]+\/v1\/internal\//;
const SERVICE_ROUTES_OUTSIDE_INTERNAL = new Set(["get /api/billing/v1/entitlements/{sub}", "post /oauth/introspect"]);
const HTTP_METHODS = ["get", "put", "post", "delete", "patch", "head", "options"] as const;

export type OpenApiDocument = { paths?: Record<string, Record<string, Record<string, unknown> | undefined>> };

export const isInternalRoute = (method: string, path: string): boolean =>
  INTERNAL_PATH.test(path) || SERVICE_ROUTES_OUTSIDE_INTERNAL.has(`${method.toLowerCase()} ${path}`);

export function checkClientAllowed(allowedClients: readonly string[], clientId: string | null): void {
  if (clientId === null || !allowedClients.includes(clientId)) {
    throw new ProblemError("forbidden", "Ten klient nie może wywołać tej trasy.", {
      reason: "client_not_allowed",
    });
  }
}

/** Funkcja zwraca trasy wewnętrzne OpenAPI bez niepustej listy `x-nexus-clients` (wynik: `METODA /ścieżka`). */
export function routesWithoutClients(openapi: OpenApiDocument): string[] {
  const violations: string[] = [];
  for (const [path, operations] of Object.entries(openapi.paths ?? {})) {
    for (const method of HTTP_METHODS) {
      const operation = operations[method];
      if (operation === undefined || !isInternalRoute(method, path)) continue;
      const clients = operation[CLIENTS_EXTENSION];
      if (!Array.isArray(clients) || clients.length === 0) violations.push(`${method.toUpperCase()} ${path}`);
    }
  }
  return violations.sort();
}

export function clientsOf(openapi: OpenApiDocument, method: string, path: string): string[] {
  const clients = openapi.paths?.[path]?.[method.toLowerCase()]?.[CLIENTS_EXTENSION];
  return Array.isArray(clients) ? (clients as string[]) : [];
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
