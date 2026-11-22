// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
import { readFileSync } from 'node:fs';
import { z } from 'zod';

const base64Key = z.string().regex(/^[A-Za-z0-9+/]{43}=$/, 'klucz AES-256 w base64 (32 bajty)');
const MIN_SECRET_LENGTH = 32;
/** Ścieżka punktów OIDC dostawcy tokenów (token, userinfo, revoke) względem wystawcy. */
const OIDC_PATH = '/oauth';

/**
 * Konfiguracja serwera Sync wyłącznie ze zmiennych środowiskowych, walidowana przy starcie.
 * Tokeny wystawia dostawca OIDC Nexus Home, a konta i płatności należą do Nexusa, więc proces potrzebuje
 * tylko bazy Sync, kluczy szyfrowania pól, wystawcy tokenów i sekretu wywołań wewnętrznych.
 */
export const configSchema = z.object({
  NODE_ENV: z.enum(['development', 'test', 'production']).default('production'),
  PORT: z.coerce.number().int().min(1).max(65535).default(8080),
  /** Adres nasłuchu: za Caddy hosta wyłącznie pętla zwrotna. */
  HOST: z.string().default('127.0.0.1'),
  /** Baza Sync w klastrze PostgreSQL Nexusa. */
  NEXUS_ONE_SYNC_DATABASE_URL: z.string().startsWith('postgres'),
  DATABASE_POOL_MAX: z.coerce.number().int().min(1).max(200).default(20),
  /** Klucze szyfrowania danych: `kid:base64,kid:base64`; pierwszy szyfruje, wszystkie deszyfrują (rotacja). */
  NEXUS_DATA_ENCRYPTION_KEYS: z.string().transform((value, context) => {
    const entries = value.split(',').map((entry) => entry.trim().split(':'));
    const keys: { id: string; key: Buffer }[] = [];
    for (const [id, key] of entries) {
      const parsed = base64Key.safeParse(key);
      if (!id || !/^[a-z0-9-]{1,32}$/.test(id) || !parsed.success) {
        context.addIssue({
          code: 'custom',
          message: 'format: kid:base64 (kid: [a-z0-9-]{1,32}, klucz 32 bajty)',
        });
        return z.NEVER;
      }
      keys.push({ id, key: Buffer.from(parsed.data, 'base64') });
    }
    return keys;
  }),
  /**
   * Interwał odpytywania serwera Sync przez przeglądarkę (`client_command.set_sync_poll_interval`,
   * ADR-0041). Nexus One nie używa powiadomień GCM/FCM, więc zmiany z innych urządzeń przychodzą
   * najpóźniej po tym czasie.
   */
  SYNC_POLL_INTERVAL_SECONDS: z.coerce.number().int().min(15).max(86_400).default(120),
  /** Wystawca tokenów (`iss`): `https://danaco-nexus.pl` albo przedsionek `https://test.danaco-nexus.pl`. */
  NEXUS_ISSUER: z.url(),
  /** Klucze publiczne wystawcy; domyślnie `<NEXUS_ISSUER>/.well-known/jwks.json`. */
  NEXUS_JWKS_URL: z.url().optional(),
  /** Punkty tokenów i profilu OIDC dla warstwy zgodności z Chromium; domyślnie `<NEXUS_ISSUER>` + ścieżka OIDC. */
  NEXUS_TOKEN_URL: z.url().optional(),
  NEXUS_USERINFO_URL: z.url().optional(),
  NEXUS_REVOKE_URL: z.url().optional(),
  /** Identyfikator klienta publicznego przeglądarki u dostawcy OIDC Nexusa. */
  NEXUS_CLIENT_ID: z.string().min(1).default('nexus-one-desktop'),
  /** Plik ze współdzielonym sekretem nagłówka `X-Nexus-One-Secret` (wywołania Nexusa, np. usunięcie konta). */
  NEXUS_ONE_SYNC_SECRET_FILE: z.string().min(1),
  LOG_LEVEL: z.enum(['fatal', 'error', 'warn', 'info', 'debug', 'trace']).default('info'),
});

export type AppConfig = Omit<
  z.infer<typeof configSchema>,
  | 'NEXUS_ONE_SYNC_DATABASE_URL'
  | 'NEXUS_JWKS_URL'
  | 'NEXUS_TOKEN_URL'
  | 'NEXUS_USERINFO_URL'
  | 'NEXUS_REVOKE_URL'
> & {
  DATABASE_URL: string;
  NEXUS_JWKS_URL: string;
  NEXUS_TOKEN_URL: string;
  NEXUS_USERINFO_URL: string;
  NEXUS_REVOKE_URL: string;
  /** Treść pliku sekretu bez końcowych białych znaków. */
  NEXUS_ONE_SYNC_SECRET: string;
};

export class ConfigError extends Error {}

function readSecret(path: string): string {
  let secret: string;
  try {
    secret = readFileSync(path, 'utf8').trim();
  } catch {
    throw new ConfigError(
      'Nieprawidłowa konfiguracja: nie można odczytać NEXUS_ONE_SYNC_SECRET_FILE',
    );
  }
  if (secret.length < MIN_SECRET_LENGTH) {
    throw new ConfigError(
      `Nieprawidłowa konfiguracja: sekret NEXUS_ONE_SYNC_SECRET_FILE krótszy niż ${MIN_SECRET_LENGTH} znaków`,
    );
  }
  return secret;
}

export function loadConfig(env: Record<string, string | undefined>): AppConfig {
  const result = configSchema.safeParse(env);
  if (!result.success) {
    const details = result.error.issues
      .map((issue) => `${issue.path.join('.')}: ${issue.message}`)
      .join('; ');
    throw new ConfigError(`Nieprawidłowa konfiguracja: ${details}`);
  }
  const { NEXUS_ONE_SYNC_DATABASE_URL, NEXUS_JWKS_URL, NEXUS_TOKEN_URL, ...rest } = result.data;
  const { NEXUS_USERINFO_URL, NEXUS_REVOKE_URL, ...config } = rest;
  const endpoint = (override: string | undefined, path: string) =>
    override ?? new URL(path, config.NEXUS_ISSUER).toString();
  return {
    ...config,
    DATABASE_URL: NEXUS_ONE_SYNC_DATABASE_URL,
    NEXUS_JWKS_URL: endpoint(NEXUS_JWKS_URL, '/.well-known/jwks.json'),
    NEXUS_TOKEN_URL: endpoint(NEXUS_TOKEN_URL, `${OIDC_PATH}/token`),
    NEXUS_USERINFO_URL: endpoint(NEXUS_USERINFO_URL, `${OIDC_PATH}/userinfo`),
    NEXUS_REVOKE_URL: endpoint(NEXUS_REVOKE_URL, `${OIDC_PATH}/revoke`),
    NEXUS_ONE_SYNC_SECRET: readSecret(config.NEXUS_ONE_SYNC_SECRET_FILE),
  };
}

export const APP_CONFIG = Symbol('APP_CONFIG');
