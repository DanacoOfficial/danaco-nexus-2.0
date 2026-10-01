import type { FastifyReply, FastifyRequest } from 'fastify';
import { randomToken, safeEqual } from '../common/crypto.js';
import { DomainError } from '../common/problem.js';
import type { TokenPair } from '../sessions/session.service.js';
import type { TokenResponse } from './schemas.js';

/**
 * Dwa sposoby przekazania refresh tokenu:
 * - klient natywny (przeglądarka Nexus, aplikacje): w treści odpowiedzi, przechowywany w magazynie systemu (DPAPI/Keychain/libsecret);
 * - portal (`X-Nexus-Client: portal`): w ciasteczku `__Host-` HttpOnly, SameSite=Strict — skrypt strony nie ma do niego dostępu.
 *   Odświeżenie z ciasteczka wymaga nagłówka `X-CSRF-Token` równego ciasteczku CSRF (double submit).
 */
export const REFRESH_COOKIE = '__Host-nexus_refresh';
export const CSRF_COOKIE = '__Host-nexus_csrf';
const COOKIE_BASE = { path: '/', secure: true, sameSite: 'strict' } as const;

export function isPortal(request: FastifyRequest): boolean {
  return request.headers['x-nexus-client'] === 'portal';
}

export function deliverTokens(
  request: FastifyRequest,
  reply: FastifyReply,
  pair: TokenPair,
  refreshTtlSeconds: number,
): TokenResponse {
  const body: TokenResponse = {
    accessToken: pair.accessToken,
    expiresIn: pair.expiresIn,
    tokenType: 'Bearer',
    sessionId: pair.sessionId,
  };
  if (!isPortal(request)) return { ...body, refreshToken: pair.refreshToken };
  void reply.setCookie(REFRESH_COOKIE, pair.refreshToken, {
    ...COOKIE_BASE,
    httpOnly: true,
    maxAge: refreshTtlSeconds,
  });
  void reply.setCookie(CSRF_COOKIE, randomToken(24), {
    ...COOKIE_BASE,
    httpOnly: false,
    maxAge: refreshTtlSeconds,
  });
  return body;
}

export function clearTokenCookies(reply: FastifyReply): void {
  void reply.clearCookie(REFRESH_COOKIE, COOKIE_BASE);
  void reply.clearCookie(CSRF_COOKIE, COOKIE_BASE);
}

/** Refresh token z treści (klient natywny) albo z ciasteczka po weryfikacji CSRF (portal). */
export function readRefreshToken(request: FastifyRequest, bodyToken: string | undefined): string {
  if (bodyToken !== undefined) return bodyToken;
  const cookie = request.cookies[REFRESH_COOKIE];
  if (cookie === undefined)
    throw new DomainError('invalid_refresh_token', 401, 'Unauthorized', 'Brak refresh tokenu');
  const csrfCookie = request.cookies[CSRF_COOKIE];
  const csrfHeader = request.headers['x-csrf-token'];
  if (
    csrfCookie === undefined ||
    typeof csrfHeader !== 'string' ||
    !safeEqual(csrfCookie, csrfHeader)
  ) {
    throw new DomainError('csrf_failed', 403, 'Forbidden', 'Nieprawidłowy token CSRF');
  }
  return cookie;
}
