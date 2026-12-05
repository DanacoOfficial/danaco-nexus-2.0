// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/token-guard/nexus-token.guard.ts
// Responsibility:   Implements nexus-token.guard.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import {
  Inject,
  Injectable,
  createParamDecorator,
  type CanActivate,
  type ExecutionContext,
} from '@nestjs/common';
import type { FastifyRequest } from 'fastify';
import { createRemoteJWKSet, jwtVerify, type JWTVerifyGetKey } from 'jose';
import { APP_CONFIG, type AppConfig } from '../config/config.js';
import { DomainError } from '../common/problem.js';

/** Stałe określają odbiorcę i zakres tokenów serwera Sync u dostawcy OIDC Nexusa. */
export const SYNC_AUDIENCE = 'nexus-one-sync';
export const SYNC_SCOPE = 'nexus.sync';
export const invalidToken = () =>
  new DomainError('invalid_token', 401, 'Unauthorized', 'Token nieprawidłowy lub wygasły');

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

export interface NexusIdentity {
  /** Pole zawiera `sub` konta Nexusa — klucz danych Sync. */
  readonly userId: string;
}

export const DANACO_NEXUS_2_JWKS = Symbol('DANACO_NEXUS_2_JWKS');

/** Stała udostępnia klucze publiczne wystawcy z pamięcią podręczną i ograniczeniem częstości pobierania (jose). */
export const nexusJwksFactory = {
  provide: DANACO_NEXUS_2_JWKS,
  inject: [APP_CONFIG],
  useFactory: (config: AppConfig): JWTVerifyGetKey =>
    createRemoteJWKSet(new URL(config.DANACO_NEXUS_2_JWKS_URL)),
};

type IdentifiedRequest = FastifyRequest & { nexus?: NexusIdentity };

/**
 * Strażnik weryfikuje access token Nexusa lokalnie przez JWKS, bez introspekcji (uzgodnione z Nexusem): ES256, `typ:
 * at+jwt`, wystawca etapu, odbiorca `nexus-one-sync` (także w tablicy odbiorców), zakres `nexus.sync`.
 * Cofnięcie urządzenia w Nexusie działa najpóźniej po wygaśnięciu tokenu (15 min).
 */
@Injectable()
export class NexusTokenGuard implements CanActivate {
  constructor(
    @Inject(APP_CONFIG) private readonly config: AppConfig,
    @Inject(DANACO_NEXUS_2_JWKS) private readonly jwks: JWTVerifyGetKey,
  ) {}

  async canActivate(context: ExecutionContext): Promise<boolean> {
    const request = context.switchToHttp().getRequest<IdentifiedRequest>();
    // Schemat `OAuth` to alias `Bearer` klienta Chromium Sync (ADR-0023).
    const match = /^(?:Bearer|OAuth) (\S+)$/.exec(request.headers.authorization ?? '');
    if (match?.[1] === undefined) throw invalidToken();
    let payload;
    try {
      ({ payload } = await jwtVerify(match[1], this.jwks, {
        issuer: this.config.DANACO_NEXUS_2_ISSUER,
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

/** Dekorator zwraca tożsamość ustawioną przez `NexusTokenGuard` (tylko na trasach chronionych tym strażnikiem). */
export const NexusAuth = createParamDecorator(
  (_data: unknown, context: ExecutionContext): NexusIdentity =>
    context.switchToHttp().getRequest<IdentifiedRequest>().nexus as NexusIdentity,
);

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
