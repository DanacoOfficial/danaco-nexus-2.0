# Nexus Account

Konta, uwierzytelnianie, MFA, passkeys, sesje i urządzenia, organizacje z SSO, subskrypcje, prawa RODO
oraz serwer protokołu Chromium Sync ekosystemu Nexus One.

| Katalog                                              | Zawartość                                                       |
| ---------------------------------------------------- | --------------------------------------------------------------- |
| `service/` (`@nexus/account-service`)                | usługa NestJS 12 (Fastify), PostgreSQL (Drizzle), Redis         |
| `portal/` (`@nexus/account-portal`)                  | portal React na komponentach Nexus Design System                |
| `packages/api-client/` (`@nexus/account-api-client`) | kontrakt OpenAPI 3.1 i klient TypeScript generowany z kontraktu |

## Funkcje usługi

- Rejestracja z potwierdzeniem adresu, logowanie hasłem (Argon2id, sprawdzanie wycieków k-anonimowo),
  blokada po nieudanych próbach, limity zapytań (okno przesuwne w Redis), audyt zdarzeń bezpieczeństwa.
- MFA: TOTP (RFC 6238) z ochroną przed powtórzeniem, kody zapasowe, passkeys (WebAuthn Level 3) — także
  logowanie bez hasła.
- Logowanie kontem Google, Microsoft, Apple, GitHub (OAuth 2.1 / OIDC, PKCE) i kontem firmowym
  (OIDC, SAML 2.0) organizacji z domeną potwierdzoną rekordem DNS TXT.
- Tokeny: access token JWT ES256 (JWKS z rotacją kluczy), refresh token z rotacją i wykrywaniem ponownego użycia,
  ciasteczka `__Host-` z ochroną CSRF dla portalu; poświadczenia przeglądarki (`/oauth2/v4/token`).
- Subskrypcje (Stripe Checkout i Customer Portal, podpisane webhooki), eksport i usunięcie danych (RODO).
- Serwer Chromium Sync (`/v1/sync/command/`) z egzekwowaniem szyfrowania end-to-end danych wrażliwych.

Decyzje: ADR-0005, 0014, 0018, 0020–0023 w repozytorium obszaru roboczego (`docs/adr/`).

## Wymagania

Node.js ≥ 24, pnpm 12, Docker lub bezrootowy podman (testy integracyjne na Testcontainers).

## Polecenia

```bash
pnpm install
pnpm build
pnpm test                                   # usługa i portal, próg pokrycia 95%
pnpm lint && pnpm typecheck
cd service && node dist/openapi.js ../packages/api-client/openapi.json   # kontrakt OpenAPI
cd portal && npx playwright test            # E2E portalu na pełnym stosie (kontenery)
```

## Konfiguracja

Wyłącznie zmienne środowiskowe walidowane przy starcie (`service/src/config/config.ts`); brak zmiennej
wymaganej zatrzymuje proces. Sekrety (klucze szyfrowania danych, SMTP, Stripe, klienci OAuth) nie trafiają
do repozytorium.
