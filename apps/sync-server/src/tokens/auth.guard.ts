import {
  Inject,
  Injectable,
  SetMetadata,
  createParamDecorator,
  type CanActivate,
  type ExecutionContext,
} from '@nestjs/common';
import { Reflector } from '@nestjs/core';
import type { FastifyRequest } from 'fastify';
import { isIP } from 'node:net';
import type { Redis } from 'ioredis';
import { REDIS } from '../redis/redis.module.js';
import { DomainError } from '../common/problem.js';
import { TokenService, invalidToken, type AccessTokenClaims, type Scope } from './token.service.js';

export const REQUIRED_SCOPE = 'nexus:required-scope';
/** Wymaga ważnego access tokenu z zakresem; bez dekoratora trasa jest publiczna. */
export const RequireScope = (scope: Scope) => SetMetadata(REQUIRED_SCOPE, scope);

export type AuthenticatedRequest = FastifyRequest & { auth?: AccessTokenClaims };

export const revokedSessionKey = (sessionId: string) => `revoked-session:${sessionId}`;

@Injectable()
export class AuthGuard implements CanActivate {
  constructor(
    private readonly reflector: Reflector,
    private readonly tokens: TokenService,
    @Inject(REDIS) private readonly redis: Redis,
  ) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    // Brak @RequireScope nie otwiera trasy: domyślnie wymagany jest zakres konta (fail closed).
    const scope =
      this.reflector.getAllAndOverride<Scope | undefined>(REQUIRED_SCOPE, [
        context.getHandler(),
        context.getClass(),
      ]) ?? 'account';
    const request = context.switchToHttp().getRequest<AuthenticatedRequest>();
    // Schemat `OAuth` to alias `Bearer` używany przez klienta Gaia Chromium (np. `/oauth2/v1/userinfo`, ADR-0023).
    const match = /^(?:Bearer|OAuth) (\S+)$/.exec(request.headers.authorization ?? '');
    if (match?.[1] === undefined) throw invalidToken();
    const claims = await this.tokens.verifyAccessToken(match[1]);
    // Unieważnienie sesji działa natychmiast mimo bezstanowych tokenów: znacznik w Redis żyje dłużej niż token.
    if ((await this.redis.exists(revokedSessionKey(claims.sessionId))) === 1) throw invalidToken();
    if (!claims.scopes.includes(scope)) {
      throw new DomainError('insufficient_scope', 403, 'Forbidden', `Wymagany zakres: ${scope}`);
    }
    request.auth = claims;
    return true;
  }
}

export const Auth = createParamDecorator(
  (_data: unknown, context: ExecutionContext): AccessTokenClaims => {
    const request = context.switchToHttp().getRequest<AuthenticatedRequest>();
    if (request.auth === undefined) throw invalidToken();
    return request.auth;
  },
);

export function requestContext(request: FastifyRequest): {
  ip: string | undefined;
  userAgent: string | undefined;
} {
  // Adres z X-Forwarded-For pochodzi od klienta — niepoprawny nie trafia do kolumny `inet` ani limitów.
  return {
    ip: isIP(request.ip) === 0 ? undefined : request.ip,
    userAgent: request.headers['user-agent'],
  };
}

export const RequestInfo = createParamDecorator((_data: unknown, context: ExecutionContext) =>
  requestContext(context.switchToHttp().getRequest<FastifyRequest>()),
);
