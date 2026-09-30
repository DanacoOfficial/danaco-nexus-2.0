import { z } from 'zod';

export const PROVIDER_IDS = ['openai', 'anthropic', 'gemini', 'openrouter', 'ollama'] as const;
export type ProviderId = (typeof PROVIDER_IDS)[number];

const base64Key = z.base64().refine((value) => Buffer.from(value, 'base64').length === 32);
const optionalSecret = z.string().min(1).optional();
/** Model w notacji `dostawca:model`, np. `anthropic:claude-sonnet-5-5`. */
const modelRef = z.string().regex(new RegExp(`^(${PROVIDER_IDS.join('|')}):[\\w.:/-]{1,128}$`));

/**
 * Konfiguracja wyłącznie ze zmiennych środowiskowych, walidowana przy starcie.
 * Brak wartości domyślnych dla sekretów i adresów zewnętrznych — brak zmiennej zatrzymuje proces.
 * Klucze serwerowe dostawców są opcjonalne: dostawca bez klucza serwerowego działa tylko z kluczem użytkownika.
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
  /** Klucze szyfrowania kluczy API użytkowników: `kid:base64,kid:base64`; pierwszy szyfruje (rotacja). */
  NEXUS_DATA_ENCRYPTION_KEYS: z.string().transform((value, context) => {
    const keys: { id: string; key: Buffer }[] = [];
    for (const [id, key] of value.split(',').map((entry) => entry.trim().split(':'))) {
      const parsed = base64Key.safeParse(key);
      if (id === undefined || !/^[a-z0-9-]{1,32}$/.test(id) || !parsed.success) {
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
  OPENAI_API_KEY: optionalSecret,
  OPENAI_BASE_URL: z.url().default('https://api.openai.com/v1'),
  ANTHROPIC_API_KEY: optionalSecret,
  ANTHROPIC_BASE_URL: z.url().default('https://api.anthropic.com'),
  GEMINI_API_KEY: optionalSecret,
  GEMINI_BASE_URL: z.url().default('https://generativelanguage.googleapis.com'),
  OPENROUTER_API_KEY: optionalSecret,
  OPENROUTER_BASE_URL: z.url().default('https://openrouter.ai/api/v1'),
  /** Serwer Ollama w infrastrukturze Nexus (opcjonalny); tryb lokalny przeglądarki łączy się z localhost sam. */
  OLLAMA_BASE_URL: z.url().optional(),
  /** Model domyślny nowych rozmów. */
  ASSISTANT_DEFAULT_MODEL: modelRef,
  /** Modele zapasowe (po przecinku), używane przy awarii dostawcy przed pierwszym fragmentem odpowiedzi. */
  ASSISTANT_FALLBACK_MODELS: z
    .string()
    .default('')
    .transform((value) =>
      value
        .split(',')
        .map((entry) => entry.trim())
        .filter(Boolean),
    )
    .pipe(z.array(modelRef)),
  /** Limit czasu połączenia z dostawcą do pierwszego fragmentu i przerwy między fragmentami. */
  PROVIDER_TIMEOUT_MS: z.coerce.number().int().min(1000).max(600_000).default(60_000),
  /** Maksymalny rozmiar dokumentu do analizy (PDF, DOCX, tekst). */
  DOCUMENT_MAX_BYTES: z.coerce
    .number()
    .int()
    .min(1024)
    .max(100 * 1024 * 1024)
    .default(20 * 1024 * 1024),
  /** Maksymalna liczba znaków tekstu dokumentu przekazywanego modelowi. */
  DOCUMENT_MAX_CHARS: z.coerce.number().int().min(1000).max(2_000_000).default(200_000),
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
