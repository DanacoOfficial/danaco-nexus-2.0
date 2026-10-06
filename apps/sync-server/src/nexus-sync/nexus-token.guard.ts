import {
  Inject,
  Injectable,
  createParamDecorator,
  type CanActivate,
  type ExecutionContext,
} from '@nestjs/common';
import type { FastifyRequest } from 'fastify';
import { createRemoteJWKSet, jwtVerify, type JWTVerifyGetKey } from 'jose';
import { APP_CONFIG } from '../config/config.js';
import { invalidToken } from '../tokens/token.service.js';
import { DomainError } from '../common/problem.js';
import type { SyncConfig } from './config.js';

/** Odbiorca i zakres tokenów serwera Sync u dostawcy OIDC Nexusa (`docs/integracje/nexus-one.md` Nexusa). */
export const SYNC_AUDIENCE = 'nexus-one-sync';
export const SYNC_SCOPE = 'nexus.sync';
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export interface NexusIdentity {
  /** `sub` konta Nexusa — klucz danych Sync. */
  readonly userId: string;
}

export const NEXUS_JWKS = Symbol('NEXUS_JWKS');

/** Klucze publiczne wystawcy z pamięcią podręczną i ograniczeniem częstości pobierania (jose). */
export const nexusJwksFactory = {
  provide: NEXUS_JWKS,
  inject: [APP_CONFIG],
  useFactory: (config: SyncConfig): JWTVerifyGetKey =>
    createRemoteJWKSet(new URL(config.NEXUS_JWKS_URL)),
};

type IdentifiedRequest = FastifyRequest & { nexus?: NexusIdentity };

/**
 * Weryfikacja access tokenu Nexusa lokalnie przez JWKS, bez introspekcji (uzgodnione z Nexusem): ES256,
 * `typ: at+jwt`, wystawca etapu, odbiorca `nexus-one-sync` (także w tablicy odbiorców), zakres `nexus.sync`.
 * Cofnięcie urządzenia w Nexusie działa najpóźniej po wygaśnięciu tokenu (15 min).
 */
@Injectable()
export class NexusTokenGuard implements CanActivate {
  constructor(
    @Inject(APP_CONFIG) private readonly config: SyncConfig,
    @Inject(NEXUS_JWKS) private readonly jwks: JWTVerifyGetKey,
  ) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest<IdentifiedRequest>();
    // Schemat `OAuth` to alias `Bearer` klienta Chromium Sync (ADR-0023).
    const match = /^(?:Bearer|OAuth) (\S+)$/.exec(request.headers.authorization ?? '');
    if (match?.[1] === undefined) throw invalidToken();
    let payload;
    try {
      ({ payload } = await jwtVerify(match[1], this.jwks, {
        issuer: this.config.NEXUS_ISSUER,
        audience: SYNC_AUDIENCE,
        algorithms: ['ES256'],
        typ: 'at+jwt',
      }));
    } catch {
      throw invalidToken();
    }
    if (typeof payload.sub !== 'string' || !UUID.test(payload.sub)) throw invalidToken();
    const scopes = typeof payload['scope'] === 'string' ? payload['scope'].split(' ') : [];
    if (!scopes.includes(SYNC_SCOPE)) {
      throw new DomainError(
        'insufficient_scope',
        403,
        'Forbidden',
        `Wymagany zakres: ${SYNC_SCOPE}`,
      );
    }
    request.nexus = { userId: payload.sub.toLowerCase() };
    return true;
  }
}

/** Tożsamość ustawiona przez `NexusTokenGuard` (dekorator tylko na trasach chronionych tym strażnikiem). */
export const NexusAuth = createParamDecorator(
  (_data: unknown, context: ExecutionContext): NexusIdentity =>
    context.switchToHttp().getRequest<IdentifiedRequest>().nexus as NexusIdentity,
);
