import { expect } from 'vitest';
import { NobleCryptoPlugin, ScureBase32Plugin, TOTP } from 'otplib';
import type { NestFastifyApplication } from '@nestjs/platform-fastify';
import { randomBytes } from 'node:crypto';
import { lastMailTo, tokenFromLink } from './mail.js';

export const DEVICE = {
  name: 'Laptop testowy',
  platform: 'linux',
  clientVersion: '154.0.1',
} as const;
export const PASSWORD = 'Poprawne-Haslo-2026!';

export function uniqueEmail(prefix = 'user'): string {
  return `${prefix}-${randomBytes(5).toString('hex')}@nexus.test`;
}

/** Każde żądanie z innego adresu IP — limity per IP nie łączą niezależnych testów. */
export function clientIp(): string {
  // Ostatni oktet 1–254: wartość 256 nie jest poprawnym adresem i kolumna `inet` odrzuciłaby zapis.
  return `10.${randomBytes(1)[0]}.${randomBytes(1)[0]}.${((randomBytes(1)[0] ?? 0) % 254) + 1}`;
}

export interface Client {
  request(
    method: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE',
    url: string,
    options?: {
      body?: unknown;
      token?: string;
      headers?: Record<string, string>;
      cookies?: Record<string, string>;
    },
  ): ReturnType<NestFastifyApplication['inject']>;
}

export function client(app: NestFastifyApplication, ip = clientIp()): Client {
  return {
    request(method, url, options = {}) {
      return app.inject({
        method,
        url,
        headers: {
          'x-forwarded-for': ip,
          'user-agent': 'vitest',
          ...(options.token === undefined ? {} : { authorization: `Bearer ${options.token}` }),
          ...options.headers,
        },
        ...(options.cookies === undefined ? {} : { cookies: options.cookies }),
        ...(options.body === undefined ? {} : { payload: options.body as Record<string, unknown> }),
      });
    },
  };
}

export async function registerVerified(
  http: Client,
  email = uniqueEmail(),
  password = PASSWORD,
): Promise<string> {
  const registered = await http.request('POST', '/v1/auth/register', {
    body: { email, password, displayName: 'Anna Test' },
  });
  expect(registered.statusCode).toBe(202);
  const token = tokenFromLink((await lastMailTo(email)).text);
  const verified = await http.request('POST', '/v1/auth/verify-email', { body: { token } });
  expect(verified.statusCode).toBe(204);
  return email;
}

export interface Tokens {
  accessToken: string;
  refreshToken: string;
  sessionId: string;
}

export async function login(
  http: Client,
  identifier: string,
  password = PASSWORD,
): Promise<Tokens> {
  const response = await http.request('POST', '/v1/auth/login', {
    body: { identifier, password, device: DEVICE },
  });
  expect(response.statusCode).toBe(200);
  const body = response.json<{ mfaRequired: boolean; tokens: Tokens }>();
  expect(body.mfaRequired).toBe(false);
  return body.tokens;
}

export function totpFor(secret: string) {
  return new TOTP({ secret, crypto: new NobleCryptoPlugin(), base32: new ScureBase32Plugin() });
}
