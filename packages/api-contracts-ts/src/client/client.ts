// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           packages/api-contracts-ts/src/client/client.ts
// Responsibility:   Implements client.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import type { SocketConnection, StreamEvent, StreamHandle, Transport } from "./transport.js";

const REQUEST_ID_HEADER = "X-Request-Id";
const IDEMPOTENCY_HEADER = "Idempotency-Key";
const PROBLEM_MEDIA_TYPE = "application/problem+json";

export interface ProblemDocument {
  type: string;
  title: string;
  status: number;
  detail: string;
  instance: string;
  request_id: string;
  [extension: string]: unknown;
}

/** Odpowiedź błędu API; `problem` jest dokumentem RFC 9457 albo `null`, gdy odpowiedź nim nie była. */
export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly problem: ProblemDocument | null,
  ) {
    super(problem?.detail ?? `Odpowiedź HTTP ${status}`);
  }

  /** Metoda zwraca identyfikator typu z katalogu błędów, na przykład `premium-required`. */
  get code(): string | null {
    return this.problem === null ? null : (this.problem.type.split("/").pop() ?? null);
  }
}

/** Ścieżka spoza `/api/<appId>/v1/`: klient nie wysyła takich żądań. */
export class ForbiddenTargetError extends Error {}

export interface ClientOptions {
  appId: string;
  transport: Transport;
}

export interface RequestOptions {
  body?: unknown;
  idempotencyKey?: string;
  signal?: AbortSignal;
}

export interface ApiClient {
  request<T>(method: string, path: string, options?: RequestOptions): Promise<T>;
  stream(path: string, onEvent: (event: StreamEvent) => void, signal?: AbortSignal): Promise<StreamHandle>;
  socket(path: string): SocketConnection;
}

async function failure(response: Response): Promise<ApiError> {
  const isProblem = (response.headers.get("Content-Type") ?? "").startsWith(PROBLEM_MEDIA_TYPE);
  const problem = isProblem ? ((await response.json().catch(() => null)) as ProblemDocument | null) : null;
  return new ApiError(response.status, problem);
}

export function createClient({ appId, transport }: ClientOptions): ApiClient {
  const prefix = `/api/${appId}/v1/`;
  const checked = (path: string): string => {
    if (!path.startsWith(prefix) || path.includes("..")) {
      throw new ForbiddenTargetError(`ścieżka musi zaczynać się od ${prefix}`);
    }
    return path;
  };

  return {
    async request<T>(method: string, path: string, options: RequestOptions = {}): Promise<T> {
      const headers: Record<string, string> = {
        Accept: "application/json",
        [REQUEST_ID_HEADER]: globalThis.crypto.randomUUID(),
      };
      const init: RequestInit = { method, headers };
      if (options.body !== undefined) {
        headers["Content-Type"] = "application/json";
        init.body = JSON.stringify(options.body);
      }
      if (options.idempotencyKey !== undefined) headers[IDEMPOTENCY_HEADER] = options.idempotencyKey;
      if (options.signal !== undefined) init.signal = options.signal;
      const response = await transport.fetch(appId, checked(path), init);
      if (!response.ok) throw await failure(response);
      return (response.status === 204 ? undefined : await response.json()) as T;
    },

    stream(path, onEvent, signal) {
      const init: RequestInit = { method: "GET", headers: { Accept: "text/event-stream" } };
      if (signal !== undefined) init.signal = signal;
      return transport.stream(appId, checked(path), init, onEvent);
    },

    socket: (path) => transport.socket(appId, checked(path)),
  };
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
