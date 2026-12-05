// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/common/problem.ts
// Responsibility:   Implements problem.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  HttpException,
  HttpStatus,
  type ArgumentsHost,
  type ExceptionFilter,
  Catch,
} from '@nestjs/common';
import type { FastifyReply, FastifyRequest } from 'fastify';
import type { Logger } from 'pino';

/**
 * Klasa jest błędem domenowym z kodem stabilnym dla klientów (pole `code` w Problem Details).
 * Typy błędów mają adres https://nexus-one.danaco.pl/problems/<code>.
 */
export class DomainError extends Error {
  constructor(
    readonly code: string,
    readonly status: number,
    readonly title: string,
    readonly detail?: string,
    readonly extensions: Record<string, unknown> = {},
  ) {
    super(detail ?? title);
  }
}

export interface ProblemDetails {
  type: string;
  title: string;
  status: number;
  code: string;
  detail?: string;
  instance?: string;
  traceId?: string;
  [extension: string]: unknown;
}

const PROBLEM_BASE = 'https://nexus-one.danaco.pl/problems/';

const STATUS_CODES: Record<number, string> = {
  400: 'bad_request',
  401: 'unauthorized',
  403: 'forbidden',
  404: 'not_found',
  405: 'method_not_allowed',
  409: 'conflict',
  413: 'payload_too_large',
  415: 'unsupported_media_type',
  429: 'too_many_requests',
};

function domainProblem(
  error: DomainError,
  instance: string,
  traceId: string | undefined,
): ProblemDetails {
  return {
    ...error.extensions,
    type: `${PROBLEM_BASE}${error.code}`,
    title: error.title,
    status: error.status,
    code: error.code,
    ...(error.detail === undefined ? {} : { detail: error.detail }),
    instance,
    traceId,
  };
}

function httpProblem(
  error: HttpException,
  instance: string,
  traceId: string | undefined,
): ProblemDetails {
  const status = error.getStatus();
  const response = error.getResponse();
  const body =
    typeof response === 'object' && response !== null ? (response as Record<string, unknown>) : {};
  const code = STATUS_CODES[status] ?? 'http_error';
  const errors = Array.isArray(body.message) ? body.message : undefined;
  return {
    type: `${PROBLEM_BASE}${code}`,
    title: typeof body.error === 'string' ? body.error : error.message,
    status,
    code: status === 400 && errors !== undefined ? 'validation_failed' : code,
    ...(errors === undefined ? {} : { errors }),
    instance,
    traceId,
  };
}

export function toProblem(
  error: unknown,
  instance: string,
  traceId: string | undefined,
): ProblemDetails {
  if (error instanceof DomainError) return domainProblem(error, instance, traceId);
  if (error instanceof HttpException) return httpProblem(error, instance, traceId);
  return {
    type: `${PROBLEM_BASE}internal_error`,
    title: 'Internal Server Error',
    status: HttpStatus.INTERNAL_SERVER_ERROR,
    code: 'internal_error',
    instance,
    traceId,
  };
}

/** Filtr zwraca każdy błąd HTTP jako `application/problem+json` (RFC 9457). Błędy 5xx są logowane ze stosem, bez szczegółów dla klienta. */
@Catch()
export class ProblemDetailsFilter implements ExceptionFilter {
  constructor(private readonly logger: Logger) {}

  catch(error: unknown, host: ArgumentsHost): void {
    const http = host.switchToHttp();
    const request = http.getRequest<FastifyRequest>();
    const reply = http.getResponse<FastifyReply>();
    const problem = toProblem(error, request.url, request.id);
    if (problem.status >= 500) {
      this.logger.error(
        { err: error, requestId: request.id, url: request.url },
        'nieobsłużony błąd',
      );
    }
    void reply
      .status(problem.status)
      .header('content-type', 'application/problem+json')
      .send(problem);
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
