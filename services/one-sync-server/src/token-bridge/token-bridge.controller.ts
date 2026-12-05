// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/token-bridge/token-bridge.controller.ts
// Responsibility:   Implements token-bridge.controller.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { Body, Controller, Get, Headers, Inject, Post, Req, Res } from '@nestjs/common';
import type { FastifyReply, FastifyRequest } from 'fastify';
import { createHash } from 'node:crypto';
import { APP_CONFIG, type AppConfig } from '../config/config.js';

/** Interfejs opisuje wynik wywołania Nexusa, który trafia do przeglądarki bez zmian (kod HTTP i JSON). */
interface Upstream {
  readonly status: number;
  readonly body: unknown;
}

/** Odświeżenia tym samym tokenem w tym czasie dostają jedną odpowiedź Nexusa (rotacja tokenu). */
export const COALESCE_WINDOW_MS = 60_000;
const UPSTREAM_TIMEOUT_MS = 15_000;

const oauthError = (error: string, description: string): Upstream => ({
  status: 400,
  body: { error, error_description: description },
});

/**
 * Kontroler jest warstwą zgodności silnika tokenów Chromium z dostawcą OIDC Danaco Nexus (ADR-0050). Chromium wymienia token
 * odświeżania pod `<google_apis>/oauth2/v4/token` w formacie Google (zakresy Google, pusty `client_secret`)
 * pobiera profil konta z `oauth2/v1/userinfo` i przy wylogowaniu unieważnia token przez `o/oauth2/revoke`; warstwa przekazuje do Nexusa zwykłe żądanie klienta
 * `nexus-one-desktop` (pełny przyznany zakres). Równoległe odświeżenia tym samym tokenem (Sync, profil,
 * asystent, chmura) łączy w jedno wywołanie, bo Nexus rotuje tokeny i unieważnia rodzinę przy ponownym użyciu;
 * nowy token odświeżania z odpowiedzi zapisuje przeglądarka (łatka 0015). Tokenów nie zapisuje — wynik
 * połączonego odświeżenia trzyma w pamięci przez `COALESCE_WINDOW_MS`.
 */
@Controller()
export class TokenBridgeController {
  private readonly refreshes = new Map<string, Promise<Upstream>>();

  constructor(@Inject(APP_CONFIG) private readonly config: AppConfig) {}

  @Post('oauth2/v4/token')
  async token(
    @Body() body: Record<string, unknown> | undefined,
    @Req() request: FastifyRequest,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    const grantType = body?.['grant_type'];
    const refreshToken = body?.['refresh_token'];
    let result: Upstream;
    if (grantType !== 'refresh_token') {
      result = oauthError('unsupported_grant_type', 'Obsługiwane wyłącznie refresh_token');
    } else if (typeof refreshToken !== 'string' || refreshToken === '') {
      result = oauthError('invalid_request', 'Brak refresh_token');
    } else {
      result = await this.refresh(refreshToken, request.ip);
    }
    await reply
      .status(result.status)
      .header('cache-control', 'no-store')
      .header('content-type', 'application/json')
      .send(JSON.stringify(result.body));
  }

  /** Metoda obsługuje wylogowanie z przeglądarki: unieważnia token odświeżania (i rodzinę urządzenia) w Nexusie (RFC
  7009). */
  @Post('o/oauth2/revoke')
  async revoke(
    @Body() body: Record<string, unknown> | undefined,
    @Req() request: FastifyRequest,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    const token = body?.['token'];
    let result: Upstream;
    if (typeof token !== 'string' || token === '') {
      result = oauthError('invalid_request', 'Brak token');
    } else {
      // Unieważniony token nie może dostać zapamiętanego wyniku połączonego odświeżenia.
      this.refreshes.delete(createHash('sha256').update(token).digest('base64url'));
      result = await this.call(this.config.DANACO_NEXUS_2_REVOKE_URL, request.ip, {
        method: 'POST',
        headers: { 'content-type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({
          token,
          token_type_hint: 'refresh_token',
          client_id: this.config.DANACO_NEXUS_2_CLIENT_ID,
        }).toString(),
      });
    }
    await reply
      .status(result.status)
      .header('cache-control', 'no-store')
      .header('content-type', 'application/json')
      .send(JSON.stringify(result.body));
  }

  @Get('oauth2/v1/userinfo')
  async userinfo(
    @Headers('authorization') authorization: string | undefined,
    @Req() request: FastifyRequest,
    @Res() reply: FastifyReply,
  ): Promise<void> {
    // Schemat `OAuth` klienta Chromium to alias `Bearer`.
    const match = /^(?:Bearer|OAuth) (\S+)$/.exec(authorization ?? '');
    const result: Upstream =
      match?.[1] === undefined
        ? { status: 401, body: { error: 'invalid_token' } }
        : await this.call(this.config.DANACO_NEXUS_2_USERINFO_URL, request.ip, {
            headers: { authorization: `Bearer ${match[1]}` },
          });
    await reply
      .status(result.status)
      .header('cache-control', 'no-store')
      .header('content-type', 'application/json')
      .send(JSON.stringify(result.body));
  }

  private refresh(refreshToken: string, clientIp: string): Promise<Upstream> {
    const key = createHash('sha256').update(refreshToken).digest('base64url');
    const pending = this.refreshes.get(key);
    if (pending !== undefined) return pending;
    const form = new URLSearchParams({
      grant_type: 'refresh_token',
      refresh_token: refreshToken,
      client_id: this.config.DANACO_NEXUS_2_CLIENT_ID,
    });
    const started = this.call(this.config.DANACO_NEXUS_2_TOKEN_URL, clientIp, {
      method: 'POST',
      headers: { 'content-type': 'application/x-www-form-urlencoded' },
      body: form.toString(),
    });
    this.refreshes.set(key, started);
    void started.finally(() => {
      setTimeout(() => this.refreshes.delete(key), COALESCE_WINDOW_MS).unref();
    });
    return started;
  }

  private async call(url: string, clientIp: string, init: RequestInit): Promise<Upstream> {
    try {
      const response = await fetch(url, {
        ...init,
        headers: { ...init.headers, accept: 'application/json', 'x-forwarded-for': clientIp },
        signal: AbortSignal.timeout(UPSTREAM_TIMEOUT_MS),
      });
      const text = await response.text();
      try {
        // Punkt unieważnienia może odpowiedzieć 200 bez treści (RFC 7009).
        return { status: response.status, body: text === '' ? {} : (JSON.parse(text) as unknown) };
      } catch {
        return {
          status: 502,
          body: { error: 'server_error', error_description: 'Nieprawidłowa odpowiedź Nexusa' },
        };
      }
    } catch {
      // Brak odpowiedzi Nexusa: błąd przejściowy dla Chromium (ponowi z odstępem), nie unieważnienie konta.
      return { status: 503, body: { error: 'temporarily_unavailable' } };
    }
  }
}

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
