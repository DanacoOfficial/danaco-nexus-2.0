import { z } from 'zod';

const base64Key = z.string().regex(/^[A-Za-z0-9+/]{43}=$/, 'klucz AES-256 w base64 (32 bajty)');

/**
 * Konfiguracja wyłącznie ze zmiennych środowiskowych, walidowana przy starcie.
 * Brak wartości domyślnych dla sekretów i adresów zewnętrznych — brak zmiennej zatrzymuje proces.
 */
export const configSchema = z.object({
  NODE_ENV: z.enum(['development', 'test', 'production']).default('production'),
  PORT: z.coerce.number().int().min(1).max(65535).default(8080),
  NEXUS_REGION: z.string().min(2),
  PUBLIC_URL: z.url(),
  PORTAL_ORIGIN: z.url(),
  DATABASE_URL: z.url(),
  DATABASE_POOL_MAX: z.coerce.number().int().min(1).max(200).default(20),
  REDIS_URL: z.url(),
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
  ACCESS_TOKEN_TTL_SECONDS: z.coerce.number().int().min(60).max(3600).default(600),
  /**
   * Interwał odpytywania serwera Sync przez przeglądarkę (`client_command.set_sync_poll_interval`,
   * ADR-0041). Nexus One nie używa powiadomień GCM/FCM, więc zmiany z innych urządzeń przychodzą
   * najpóźniej po tym czasie.
   */
  SYNC_POLL_INTERVAL_SECONDS: z.coerce.number().int().min(15).max(86_400).default(120),
  REFRESH_TOKEN_TTL_SECONDS: z.coerce
    .number()
    .int()
    .min(3600)
    .default(30 * 24 * 3600),
  SIGNING_KEY_ROTATION_DAYS: z.coerce.number().int().min(1).max(365).default(30),
  SMTP_URL: z.url(),
  MAIL_FROM: z.string().min(3),
  WEBAUTHN_RP_ID: z.string().min(1),
  WEBAUTHN_RP_NAME: z.string().default('Nexus One'),
  WEBAUTHN_ORIGINS: z
    .string()
    .transform((value) => value.split(',').map((origin) => origin.trim()))
    .pipe(z.array(z.url()).min(1)),
  CLOUD_INTERNAL_URL: z.url(),
  /** Adres API Pwned Passwords (zakresy k-anonimowe) albo `disabled`; zapytanie wysyła tylko 5 znaków skrótu SHA-1. */
  PWNED_PASSWORDS_URL: z
    .union([z.url(), z.literal('disabled')])
    .default('https://api.pwnedpasswords.com'),
  /**
   * Logowanie kontem zewnętrznym (OAuth 2.1 / OIDC). Dostawca jest włączony, gdy ma identyfikator klienta
   * i sekret (Apple: identyfikator zespołu, klucza i klucz prywatny ES256 w PEM). Adresy wydawców
   * nadpisuje się wyłącznie w testach i środowiskach z własnym IdP.
   */
  OAUTH_GOOGLE_CLIENT_ID: z.string().min(1).optional(),
  OAUTH_GOOGLE_CLIENT_SECRET: z.string().min(1).optional(),
  OAUTH_GOOGLE_ISSUER: z.url().default('https://accounts.google.com'),
  OAUTH_MICROSOFT_CLIENT_ID: z.string().min(1).optional(),
  OAUTH_MICROSOFT_CLIENT_SECRET: z.string().min(1).optional(),
  /** Wydawca `common` przyjmuje konta osobiste i firmowe; `tid` z tokenu trafia do weryfikacji wydawcy. */
  OAUTH_MICROSOFT_ISSUER: z.url().default('https://login.microsoftonline.com/common/v2.0'),
  OAUTH_APPLE_CLIENT_ID: z.string().min(1).optional(),
  OAUTH_APPLE_TEAM_ID: z.string().min(1).optional(),
  OAUTH_APPLE_KEY_ID: z.string().min(1).optional(),
  OAUTH_APPLE_PRIVATE_KEY: z.string().min(1).optional(),
  OAUTH_APPLE_ISSUER: z.url().default('https://appleid.apple.com'),
  OAUTH_GITHUB_CLIENT_ID: z.string().min(1).optional(),
  OAUTH_GITHUB_CLIENT_SECRET: z.string().min(1).optional(),
  OAUTH_GITHUB_WEB_URL: z.url().default('https://github.com'),
  OAUTH_GITHUB_API_URL: z.url().default('https://api.github.com'),
  /**
   * Płatności (Stripe). Bez klucza płatności są wyłączone: konta działają w planie przypisanym
   * ręcznie lub przez SSO (BLOCKERS.md B9). Adres API nadpisywany wyłącznie w testach.
   */
  STRIPE_SECRET_KEY: z.string().startsWith('sk_').optional(),
  STRIPE_WEBHOOK_SECRET: z.string().startsWith('whsec_').optional(),
  STRIPE_PRICE_PLUS: z.string().startsWith('price_').optional(),
  STRIPE_PRICE_BUSINESS: z.string().startsWith('price_').optional(),
  STRIPE_API_URL: z.url().default('https://api.stripe.com'),
  /** Tylko poza produkcją: IdP testowy po HTTP. */
  OAUTH_ALLOW_INSECURE_ISSUERS: z
    .enum(['true', 'false'])
    .default('false')
    .transform((value) => value === 'true'),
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
  if (result.data.NODE_ENV === 'production' && result.data.OAUTH_ALLOW_INSECURE_ISSUERS) {
    throw new ConfigError(
      'Nieprawidłowa konfiguracja: OAUTH_ALLOW_INSECURE_ISSUERS niedozwolone w produkcji',
    );
  }
  return result.data;
}

export const APP_CONFIG = Symbol('APP_CONFIG');
