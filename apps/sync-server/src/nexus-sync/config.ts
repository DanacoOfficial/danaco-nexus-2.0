import { readFileSync } from 'node:fs';
import { z } from 'zod';
import { ConfigError, configSchema } from '../config/config.js';

/**
 * Konfiguracja trybu serwera Sync Nexus One (ADR-0042): tokeny wystawia dostawca OIDC Danaco Nexus,
 * konta i płatności należą do Nexusa, więc proces potrzebuje tylko bazy Sync, kluczy szyfrowania pól,
 * wystawcy tokenów i sekretu wywołań wewnętrznych.
 */
export const syncConfigSchema = z.object({
  NODE_ENV: configSchema.shape.NODE_ENV,
  PORT: configSchema.shape.PORT,
  /** Adres nasłuchu: za Caddy hosta wyłącznie pętla zwrotna. */
  HOST: z.string().default('127.0.0.1'),
  /** Baza Sync w klastrze PostgreSQL Nexusa (`/etc/danaco/nexus-one/sync-db*.env`, gniazdo uniksowe). */
  NEXUS_ONE_SYNC_DATABASE_URL: z.string().startsWith('postgres'),
  DATABASE_POOL_MAX: configSchema.shape.DATABASE_POOL_MAX,
  NEXUS_DATA_ENCRYPTION_KEYS: configSchema.shape.NEXUS_DATA_ENCRYPTION_KEYS,
  SYNC_POLL_INTERVAL_SECONDS: configSchema.shape.SYNC_POLL_INTERVAL_SECONDS,
  /** Wystawca tokenów (`iss`): `https://danaco-nexus.pl` albo przedsionek `https://test.danaco-nexus.pl`. */
  NEXUS_ISSUER: z.url(),
  /** Klucze publiczne wystawcy; domyślnie `<NEXUS_ISSUER>/.well-known/jwks.json`. */
  NEXUS_JWKS_URL: z.url().optional(),
  /** Punkt tokenów i profil OIDC Nexusa dla warstwy zgodności z Chromium; domyślnie `<NEXUS_ISSUER>/oauth/…`. */
  NEXUS_TOKEN_URL: z.url().optional(),
  NEXUS_USERINFO_URL: z.url().optional(),
  NEXUS_REVOKE_URL: z.url().optional(),
  /** Identyfikator klienta publicznego przeglądarki u dostawcy OIDC Nexusa. */
  NEXUS_CLIENT_ID: z.string().min(1).default('nexus-one-desktop'),
  /** Plik ze współdzielonym sekretem nagłówka `X-Nexus-One-Sekret` (wywołania Nexusa, np. usunięcie konta). */
  NEXUS_ONE_SYNC_SEKRET_FILE: z.string().min(1),
  LOG_LEVEL: configSchema.shape.LOG_LEVEL,
});

export type SyncConfig = Omit<
  z.infer<typeof syncConfigSchema>,
  | 'NEXUS_ONE_SYNC_DATABASE_URL'
  | 'NEXUS_JWKS_URL'
  | 'NEXUS_TOKEN_URL'
  | 'NEXUS_USERINFO_URL'
  | 'NEXUS_REVOKE_URL'
> & {
  /** Nazwy pól wspólne z `AppConfig` — `DatabaseModule` i `SyncService` działają w obu trybach. */
  DATABASE_URL: string;
  NEXUS_JWKS_URL: string;
  NEXUS_TOKEN_URL: string;
  NEXUS_USERINFO_URL: string;
  NEXUS_REVOKE_URL: string;
  /** Treść pliku sekretu bez końcowych białych znaków. */
  NEXUS_ONE_SYNC_SEKRET: string;
};

const MIN_SECRET_LENGTH = 32;

export function loadSyncConfig(env: Record<string, string | undefined>): SyncConfig {
  const result = syncConfigSchema.safeParse(env);
  if (!result.success) {
    const details = result.error.issues
      .map((issue) => `${issue.path.join('.')}: ${issue.message}`)
      .join('; ');
    throw new ConfigError(`Nieprawidłowa konfiguracja: ${details}`);
  }
  const {
    NEXUS_ONE_SYNC_DATABASE_URL,
    NEXUS_JWKS_URL,
    NEXUS_TOKEN_URL,
    NEXUS_USERINFO_URL,
    NEXUS_REVOKE_URL,
    ...rest
  } = result.data;
  let secret: string;
  try {
    secret = readFileSync(rest.NEXUS_ONE_SYNC_SEKRET_FILE, 'utf8').trim();
  } catch {
    throw new ConfigError(
      'Nieprawidłowa konfiguracja: nie można odczytać NEXUS_ONE_SYNC_SEKRET_FILE',
    );
  }
  if (secret.length < MIN_SECRET_LENGTH) {
    throw new ConfigError(
      `Nieprawidłowa konfiguracja: sekret NEXUS_ONE_SYNC_SEKRET_FILE krótszy niż ${MIN_SECRET_LENGTH} znaków`,
    );
  }
  return {
    ...rest,
    DATABASE_URL: NEXUS_ONE_SYNC_DATABASE_URL,
    NEXUS_JWKS_URL:
      NEXUS_JWKS_URL ?? new URL('/.well-known/jwks.json', rest.NEXUS_ISSUER).toString(),
    NEXUS_TOKEN_URL: NEXUS_TOKEN_URL ?? new URL('/oauth/token', rest.NEXUS_ISSUER).toString(),
    NEXUS_USERINFO_URL:
      NEXUS_USERINFO_URL ?? new URL('/oauth/userinfo', rest.NEXUS_ISSUER).toString(),
    NEXUS_REVOKE_URL: NEXUS_REVOKE_URL ?? new URL('/oauth/revoke', rest.NEXUS_ISSUER).toString(),
    NEXUS_ONE_SYNC_SEKRET: secret,
  };
}
