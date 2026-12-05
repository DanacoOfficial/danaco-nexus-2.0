// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/test/reference-service.ts
// Responsibility:   Implements reference-service.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { createServer, type IncomingMessage, type Server, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import {
  authenticate,
  bearerToken,
  checkClientAllowed,
  internalError,
  ProblemError,
  requireScope,
  resolveRequestId,
  type AuthConfig,
  type TokenClaims,
  type TokenVerifier,
} from "../src/index.js";

const PREFIX = "/api/ref/v1";
const ITEMS: Record<string, string> = { "item-1": "account-1" };
const LISTED_CLIENTS = ["nexus-platform-service"];

export const referenceOpenApi = (unlistedInternalRoute: boolean) => ({
  paths: {
    [`${PREFIX}/internal/ping`]: { get: { "x-nexus-clients": LISTED_CLIENTS } },
    ...(unlistedInternalRoute ? { [`${PREFIX}/internal/unlisted`]: { get: {} } } : {}),
    [`${PREFIX}/items/{item_id}`]: { get: {} },
  },
});

async function readBody(request: IncomingMessage): Promise<string> {
  const chunks: Buffer[] = [];
  for await (const chunk of request) chunks.push(chunk as Buffer);
  return Buffer.concat(chunks).toString("utf-8");
}

function sendProblem(response: ServerResponse, error: ProblemError, path: string, requestId: string): void {
  const document = error.document(path, requestId);
  response.writeHead(error.status, { ...error.headers(), "X-Request-Id": requestId });
  response.end(JSON.stringify(document));
}

type Handler = (claims: TokenClaims, body: string) => unknown;

function routeTable(): Record<string, Handler> {
  return {
    [`GET ${PREFIX}/items/item-1`]: (claims) => {
      requireScope(claims, "nexus.ref.read");
      if (ITEMS["item-1"] !== claims.sub) throw new ProblemError("not-found", "Nie znaleziono zasobu.");
      return { id: "item-1" };
    },
    [`POST ${PREFIX}/items`]: (claims, body) => {
      requireScope(claims, "nexus.ref.write");
      const name = (JSON.parse(body || "{}") as { name?: string }).name;
      if (!name) {
        throw new ProblemError("validation-failed", "Niepoprawne dane żądania.", {
          errors: [{ pointer: "/name", detail: "Pole jest wymagane.", code: "required" }],
        });
      }
      return { name };
    },
    [`GET ${PREFIX}/admin`]: (claims) => (requireScope(claims, "nexus.ref.admin"), {}),
    [`GET ${PREFIX}/failure`]: () => {
      throw new Error("secret-internal-detail");
    },
    [`GET ${PREFIX}/premium/report`]: (claims) => {
      if (claims.raw["plan"] === "free") {
        throw new ProblemError("premium-required", "Ta funkcja wymaga wyższego planu.", { reason: "plan_without_ai" });
      }
      return {};
    },
    [`GET ${PREFIX}/internal/ping`]: (claims) => {
      requireScope(claims, "nexus.ref.internal");
      checkClientAllowed(LISTED_CLIENTS, claims.clientId);
      return {};
    },
  };
}

const NATIVE_ROUTE = `GET ${PREFIX}/native/whoami`;

async function nativeWhoami(request: IncomingMessage, verifier: TokenVerifier): Promise<unknown> {
  const config: AuthConfig = {
    appId: "ref",
    verifier,
    resolveSession: async () => null,
    allowedOrigins: new Set(),
  };
  const principal = await authenticate(
    { method: request.method ?? "GET", headers: request.headers, cookies: {} },
    config,
  );
  return { sub: principal.sub, client_id: principal.clientId };
}

/** Funkcja tworzy usługę wzorcową: najmniejsze API spełniające kontrakty wspólne, dla testu kontraktowego wspólnego
/** (overview.md, załącznik „Konwencje API”). */
export function createReferenceServer(verifier: TokenVerifier): Server {
  const routes = routeTable();
  return createServer(async (request, response) => {
    const path = new URL(request.url ?? "/", "http://localhost").pathname;
    const requestId = resolveRequestId(request.headers as Record<string, string>);
    try {
      const route = `${request.method} ${path}`;
      const handler = routes[route];
      if (handler === undefined && route !== NATIVE_ROUTE) {
        throw new ProblemError("not-found", "Nie znaleziono zasobu.");
      }
      const result =
        handler === undefined
          ? await nativeWhoami(request, verifier)
          : handler(await verifier.verify(bearerToken(request.headers.authorization)), await readBody(request));
      response.writeHead(200, { "Content-Type": "application/json", "X-Request-Id": requestId });
      response.end(JSON.stringify(result));
    } catch (error) {
      if (!(error instanceof ProblemError)) console.error(`błąd nieobsłużony, request_id=${requestId}`, error);
      sendProblem(response, error instanceof ProblemError ? error : internalError(), path, requestId);
    }
  });
}

export const baseUrl = (server: Server): string => `http://127.0.0.1:${(server.address() as AddressInfo).port}`;

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
