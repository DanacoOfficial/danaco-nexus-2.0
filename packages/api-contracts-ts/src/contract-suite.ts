// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/contract-suite.ts
// Responsibility:   Implements contract-suite.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { routesWithoutClients, type OpenApiDocument } from "./internal-routes.js";
import { checkProblemDocument, PROBLEM_MEDIA_TYPE } from "./problems.js";
import { isValidRequestId, REQUEST_ID_HEADER } from "./request-id.js";

/** Interfejs opisuje przypadek testu kontraktowego wspólnego (overview.md, załącznik „Konwencje API”, sekcja „Test
/** kontraktowy wspólny”), uruchamianego przez repozytorium na własnym API. */
export interface ContractCase {
  method: string;
  path: string;
  headers?: Record<string, string>;
  json?: unknown;
}

export interface ContractResponse {
  status: number;
  headers: Record<string, string>;
  body: unknown;
  text: string;
}

export interface ContractTarget {
  send: (request: ContractCase) => Promise<ContractResponse>;
  openapi: OpenApiDocument;
  unauthenticated: ContractCase;
  forbidden: ContractCase;
  missing: ContractCase;
  invalid: ContractCase;
  serverError: ContractCase;
  otherAccountResource: ContractCase;
  exceptionMarker: string;
  freeAccountPremium?: ContractCase;
}

export interface Sender {
  send: (request: ContractCase) => Promise<ContractResponse>;
}

const label = (request: ContractCase): string => `${request.method} ${request.path}`;
const header = (response: ContractResponse, name: string): string | undefined =>
  response.headers[name.toLowerCase()];

export async function problemViolations(
  target: Sender,
  request: ContractCase,
  expectedStatus: number,
): Promise<string[]> {
  const response = await target.send(request);
  const where = label(request);
  if (response.status !== expectedStatus) return [`${where}: status ${response.status} zamiast ${expectedStatus}`];
  const issues: string[] = [];
  if (!(header(response, "Content-Type") ?? "").startsWith(PROBLEM_MEDIA_TYPE)) {
    issues.push(`${where}: Content-Type inny niż ${PROBLEM_MEDIA_TYPE}`);
  }
  const requestId = header(response, REQUEST_ID_HEADER);
  if (!isValidRequestId(requestId)) issues.push(`${where}: brak poprawnego nagłówka ${REQUEST_ID_HEADER}`);
  const document = (response.body ?? {}) as Record<string, unknown>;
  issues.push(...checkProblemDocument(document).map((issue) => `${where}: ${issue}`));
  if (document["request_id"] !== requestId) issues.push(`${where}: request_id w treści różni się od nagłówka`);
  if (document["instance"] !== request.path) issues.push(`${where}: instance różni się od ścieżki żądania`);
  return issues;
}

export async function serverErrorViolations(target: ContractTarget): Promise<string[]> {
  const issues = await problemViolations(target, target.serverError, 500);
  const { text } = await target.send(target.serverError);
  const leaked = text.includes(target.exceptionMarker) || text.includes("Traceback");
  return leaked ? [...issues, "odpowiedź 500 zawiera treść wyjątku"] : issues;
}

export async function contractViolations(target: ContractTarget): Promise<string[]> {
  const issues = [
    ...(await problemViolations(target, target.unauthenticated, 401)),
    ...(await problemViolations(target, target.forbidden, 403)),
    ...(await problemViolations(target, target.missing, 404)),
    ...(await problemViolations(target, target.invalid, 422)),
    ...(await problemViolations(target, target.otherAccountResource, 404)),
    ...(await serverErrorViolations(target)),
  ];
  if (target.freeAccountPremium !== undefined) {
    issues.push(...(await problemViolations(target, target.freeAccountPremium, 402)));
  }
  issues.push(...routesWithoutClients(target.openapi).map((route) => `trasa wewnętrzna bez x-nexus-clients: ${route}`));
  return issues;
}

export async function assertContract(target: ContractTarget): Promise<void> {
  const issues = await contractViolations(target);
  if (issues.length > 0) throw new Error(`naruszenia kontraktu wspólnego:\n${issues.join("\n")}`);
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
