import { z } from 'zod';

/**
 * Konfiguracja wyłącznie ze zmiennych środowiskowych, walidowana przy starcie.
 * Brak wartości domyślnych dla sekretów i adresów zewnętrznych — brak zmiennej zatrzymuje proces.
 */
export const configSchema = z.object({
  NODE_ENV: z.enum(['development', 'test', 'production']).default('production'),
  PORT: z.coerce.number().int().min(1).max(65535).default(8080),
  NEXUS_REGION: z.string().min(2),
  PUBLIC_URL: z.url(),
  DATABASE_URL: z.url(),
  DATABASE_POOL_MAX: z.coerce.number().int().min(1).max(200).default(20),
  /** Wydawca tokenów i klucze publiczne Nexus Account. */
  ACCOUNT_ISSUER: z.url(),
  ACCOUNT_JWKS_URL: z.url(),
  /** Adres wewnętrzny Account (limity planów `GET /v1/plans`). */
  ACCOUNT_INTERNAL_URL: z.url(),
  /** Magazyn obiektowy zgodny z S3 (MinIO lokalnie). Obiekty zapisywane z SSE-S3 (AES-256). */
  S3_ENDPOINT: z.url(),
  S3_REGION: z.string().min(1).default('us-east-1'),
  S3_BUCKET: z.string().min(3),
  S3_ACCESS_KEY_ID: z.string().min(1),
  S3_SECRET_ACCESS_KEY: z.string().min(1),
  S3_FORCE_PATH_STYLE: z
    .enum(['true', 'false'])
    .default('true')
    .transform((value) => value === 'true'),
  /** clamd (INSTREAM) — skanowanie antywirusowe każdego wgranego pliku. */
  CLAMAV_HOST: z.string().min(1),
  CLAMAV_PORT: z.coerce.number().int().min(1).max(65535).default(3310),
  /** Rozmiar części uploadu wieloczęściowego (S3: min. 5 MiB poza ostatnią częścią). */
  UPLOAD_PART_SIZE: z.coerce
    .number()
    .int()
    .min(5 * 1024 * 1024)
    .max(512 * 1024 * 1024)
    .default(8 * 1024 * 1024),
  /** Czas życia nieukończonego uploadu (godziny) — potem jest przerywany i porządkowany. */
  UPLOAD_TTL_HOURS: z.coerce.number().int().min(1).max(168).default(24),
  TRASH_RETENTION_DAYS: z.coerce.number().int().min(1).max(365).default(30),
  OTEL_EXPORTER_OTLP_ENDPOINT: z.url().optional(),
  LOG_LEVEL: z.enum(['fatal', 'error', 'warn', 'info', 'debug', 'trace']).default('info'),
});

export type AppConfig = z.infer<typeof configSchema>;

export class ConfigError extends Error {}

export function loadConfig(env: Record<string, string | undefined>): AppConfig {
  const result = configSchema.safeParse(env);
  if (!result.success) {
    const details = result.error.issues
      .map((issue) => `${issue.path.join('.')}: ${issue.message}`)
      .join('; ');
    throw new ConfigError(`Nieprawidłowa konfiguracja: ${details}`);
  }
  return result.data;
}

export const APP_CONFIG = Symbol('APP_CONFIG');
