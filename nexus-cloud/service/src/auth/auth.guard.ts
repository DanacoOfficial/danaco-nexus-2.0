import {
  Inject,
  Injectable,
  SetMetadata,
  applyDecorators,
  createParamDecorator,
  type CanActivate,
  type ExecutionContext,
} from '@nestjs/common';
import { Reflector } from '@nestjs/core';
import type { FastifyRequest } from 'fastify';
import { createRemoteJWKSet, jwtVerify, type JWTVerifyGetKey } from 'jose';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DomainError } from '../common/problem.js';

export interface Principal {
  readonly userId: string;
  readonly plan: string;
  readonly scopes: readonly string[];
}

type Audience = 'user' | 'internal';
const AUDIENCE = { user: 'nexus', internal: 'nexus-internal' } as const;
const AUDIENCE_KEY = 'nexus:audience';
const SCOPE_KEY = 'nexus:scope';
const PUBLIC_KEY = 'nexus:public';

/** Trasy wywoływane przez inne usługi Nexus tokenem usługowym (`aud = nexus-internal`). */
export const InternalOnly = (scope: string) =>
  applyDecorators(SetMetadata(AUDIENCE_KEY, 'internal'), SetMetadata(SCOPE_KEY, scope));
export const RequireScope = (scope: string) => SetMetadata(SCOPE_KEY, scope);
/** Trasy bez tokenu (publiczne linki udostępniania) — dostęp wynika z samego tokenu linku. */
export const Public = () => SetMetadata(PUBLIC_KEY, true);

export const invalidToken = () =>
  new DomainError('invalid_token', 401, 'Unauthorized', 'Token nieprawidłowy lub wygasły');

export const JWKS = Symbol('JWKS');
export const jwksProvider = {
  provide: JWKS,
  inject: [APP_CONFIG],
  useFactory: (config: AppConfig): JWTVerifyGetKey =>
    createRemoteJWKSet(new URL(config.ACCOUNT_JWKS_URL), { cooldownDuration: 30_000 }),
};

type AuthenticatedRequest = FastifyRequest & { principal?: Principal };

/**
 * Weryfikacja tokenów Nexus Account kluczami z JWKS (bez wywołania Account przy każdym żądaniu).
 * Unieważnienie sesji w Account obowiązuje w Cloud najpóźniej po wygaśnięciu tokenu (10 minut).
 */
@Injectable()
export class AuthGuard implements CanActivate {
  constructor(
    private readonly reflector: Reflector,
    @Inject(JWKS) private readonly jwks: JWTVerifyGetKey,
    @Inject(APP_CONFIG) private readonly config: AppConfig,
  ) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const targets = [context.getHandler(), context.getClass()];
    if (this.reflector.getAllAndOverride<boolean | undefined>(PUBLIC_KEY, targets) === true)
      return true;
    const audience: Audience =
      this.reflector.getAllAndOverride<Audience | undefined>(AUDIENCE_KEY, targets) ?? 'user';
    const scope =
      this.reflector.getAllAndOverride<string | undefined>(SCOPE_KEY, targets) ?? 'cloud';
    const request = context.switchToHttp().getRequest<AuthenticatedRequest>();
    const header = request.headers.authorization;
    if (header === undefined || !header.startsWith('Bearer ')) throw invalidToken();
    let payload;
    try {
      ({ payload } = await jwtVerify(header.slice('Bearer '.length), this.jwks, {
        issuer: this.config.ACCOUNT_ISSUER,
        audience: AUDIENCE[audience],
        algorithms: ['ES256'],
        typ: 'at+jwt',
      }));
    } catch {
      throw invalidToken();
    }
    const scopes = String(payload.scope ?? '').split(' ');
    if (!scopes.includes(scope)) {
      throw new DomainError('insufficient_scope', 403, 'Forbidden', `Wymagany zakres: ${scope}`);
    }
    request.principal = {
      userId: String(payload.sub),
      plan: String(payload.plan ?? 'free'),
      scopes,
    };
    return true;
  }
}

export const CurrentPrincipal = createParamDecorator(
  (_data: unknown, context: ExecutionContext) => {
    // Ustawiany przez AuthGuard, który poprzedza każdy handler z tym dekoratorem.
    return context.switchToHttp().getRequest<AuthenticatedRequest>().principal as Principal;
  },
);
