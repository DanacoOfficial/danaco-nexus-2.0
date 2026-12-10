// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// https://github.com/DanacoOfficial | support@danaco-group.pl
//
// Module:           services/one-sync-server/src/config/config.ts
// Responsibility:   Implements config.
// Dependencies:     none
// Author:           Danaco Official
// Version:          1.0.0, 2026-12-05
// License:          see the LICENSE file or https://www.danaco-group.pl
import { readFileSync } from 'node:fs';
import { z } from 'zod';

const base64Key = z.string().regex(/^[A-Za-z0-9+/]{43}=$/, 'klucz AES-256 w base64 (32 bajty)');
const MIN_SECRET_LENGTH = 32;
/** Stała zawiera ścieżkę punktów OIDC dostawcy tokenów (token, userinfo, revoke) względem wystawcy. */
const OIDC_PATH = '/oauth';

/**
 * Schemat opisuje konfigurację serwera Sync wyłącznie ze zmiennych środowiskowych, walidowaną przy starcie.
 * Tokeny wystawia dostawca OIDC Nexus Home, a konta i płatności należą do Nexusa, więc proces potrzebuje
 * tylko bazy Sync, kluczy szyfrowania pól, wystawcy tokenów i sekretu wywołań wewnętrznych.
 */
export const configSchema = z.object({
  NODE_ENV: z.enum(['development', 'test', 'production']).default('production'),
  PORT: z.coerce.number().int().min(1).max(65535).default(8080),
  /** Adres nasłuchu: za Caddy hosta serwer słucha wyłącznie na pętli zwrotnej. */
  HOST: z.string().default('127.0.0.1'),
  /** Pole zawiera adres bazy Sync w klastrze PostgreSQL Nexusa. */
  DANACO_NEXUS_2_ONE_SYNC_DATABASE_URL: z.string().startsWith('postgres'),
  DATABASE_POOL_MAX: z.coerce.number().int().min(1).max(200).default(20),
  /** Klucze szyfrowania danych: `kid:base64,kid:base64`; pierwszy szyfruje, wszystkie deszyfrują (rotacja). */
  DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS: z.string().transform((value, context) => {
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
   * Pole zawiera interwał odpytywania serwera Sync przez przeglądarkę (`client_command.set_sync_poll_interval`,
   * ADR-0041). Nexus One nie używa powiadomień GCM/FCM, więc zmiany z innych urządzeń przychodzą
   * najpóźniej po tym czasie.
   */
  SYNC_POLL_INTERVAL_SECONDS: z.coerce.number().int().min(15).max(86_400).default(120),
  /** Pole zawiera wystawcę tokenów (`iss`): `https://danaco-nexus.pl` albo adres środowiska testowego. */
  DANACO_NEXUS_2_ISSUER: z.url(),
  /** Pole zawiera adres kluczy publicznych wystawcy; domyślnie jest to
  /** `<DANACO_NEXUS_2_ISSUER>/.well-known/jwks.json`. */
  DANACO_NEXUS_2_JWKS_URL: z.url().optional(),
  /** Pola zawierają adresy punktów tokenów i profilu OIDC dla warstwy zgodności z Chromium; domyślnie jest to
  /** `<DANACO_NEXUS_2_ISSUER>` + ścieżka OIDC. */
  DANACO_NEXUS_2_TOKEN_URL: z.url().optional(),
  DANACO_NEXUS_2_USERINFO_URL: z.url().optional(),
  DANACO_NEXUS_2_REVOKE_URL: z.url().optional(),
  /** Pole zawiera identyfikator klienta publicznego przeglądarki u dostawcy OIDC Nexusa. */
  DANACO_NEXUS_2_CLIENT_ID: z.string().min(1).default('nexus-one-desktop'),
  /** Pole zawiera ścieżkę pliku ze współdzielonym sekretem nagłówka `X-Nexus-One-Secret` (wywołania Nexusa, na
  /** przykład usunięcie konta). */
  DANACO_NEXUS_2_ONE_SYNC_SECRET_FILE: z.string().min(1),
  LOG_LEVEL: z.enum(['fatal', 'error', 'warn', 'info', 'debug', 'trace']).default('info'),
});

export type AppConfig = Omit<
  z.infer<typeof configSchema>,
  | 'DANACO_NEXUS_2_ONE_SYNC_DATABASE_URL'
  | 'DANACO_NEXUS_2_JWKS_URL'
  | 'DANACO_NEXUS_2_TOKEN_URL'
  | 'DANACO_NEXUS_2_USERINFO_URL'
  | 'DANACO_NEXUS_2_REVOKE_URL'
> & {
  DATABASE_URL: string;
  DANACO_NEXUS_2_JWKS_URL: string;
  DANACO_NEXUS_2_TOKEN_URL: string;
  DANACO_NEXUS_2_USERINFO_URL: string;
  DANACO_NEXUS_2_REVOKE_URL: string;
  /** Pole zawiera treść pliku sekretu bez końcowych białych znaków. */
  DANACO_NEXUS_2_ONE_SYNC_SECRET: string;
};

export class ConfigError extends Error {}

function readSecret(path: string): string {
  let secret: string;
  try {
    secret = readFileSync(path, 'utf8').trim();
  } catch {
    throw new ConfigError(
      'Nieprawidłowa konfiguracja: nie można odczytać DANACO_NEXUS_2_ONE_SYNC_SECRET_FILE',
    );
  }
  if (secret.length < MIN_SECRET_LENGTH) {
    throw new ConfigError(
      `Nieprawidłowa konfiguracja: sekret DANACO_NEXUS_2_ONE_SYNC_SECRET_FILE krótszy niż ${MIN_SECRET_LENGTH} znaków`,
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
  const {
    DANACO_NEXUS_2_ONE_SYNC_DATABASE_URL,
    DANACO_NEXUS_2_JWKS_URL,
    DANACO_NEXUS_2_TOKEN_URL,
    ...rest
  } = result.data;
  const { DANACO_NEXUS_2_USERINFO_URL, DANACO_NEXUS_2_REVOKE_URL, ...config } = rest;
  const endpoint = (override: string | undefined, path: string) =>
    override ?? new URL(path, config.DANACO_NEXUS_2_ISSUER).toString();
  return {
    ...config,
    DATABASE_URL: DANACO_NEXUS_2_ONE_SYNC_DATABASE_URL,
    DANACO_NEXUS_2_JWKS_URL: endpoint(DANACO_NEXUS_2_JWKS_URL, '/.well-known/jwks.json'),
    DANACO_NEXUS_2_TOKEN_URL: endpoint(DANACO_NEXUS_2_TOKEN_URL, `${OIDC_PATH}/token`),
    DANACO_NEXUS_2_USERINFO_URL: endpoint(DANACO_NEXUS_2_USERINFO_URL, `${OIDC_PATH}/userinfo`),
    DANACO_NEXUS_2_REVOKE_URL: endpoint(DANACO_NEXUS_2_REVOKE_URL, `${OIDC_PATH}/revoke`),
    DANACO_NEXUS_2_ONE_SYNC_SECRET: readSecret(config.DANACO_NEXUS_2_ONE_SYNC_SECRET_FILE),
  };
}

export const APP_CONFIG = Symbol('APP_CONFIG');

// Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
// Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
// Support: support@danaco-group.pl
