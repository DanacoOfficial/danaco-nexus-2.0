# Kontrakty API

Źródłem prawdy są dokumenty OpenAPI 3.1 generowane z kodu każdej usługi (`pnpm openapi` → `openapi/openapi.json`)
i publikowane jako artefakt CI. Klienci TypeScript (`openapi-typescript` + `openapi-fetch`) są generowane z tych plików.
Tabela poniżej jest przeglądem — szczegóły schematów wyłącznie w OpenAPI.

| Usługa | Prefiks | Zasoby |
|---|---|---|
| nexus-account | `/v1/auth` | `register`, `verify-email`, `login`, `mfa/totp`, `mfa/passkey/options`, `mfa/passkey/verify`, `mfa/recovery`, `token/refresh`, `logout`, `password/forgot`, `password/reset`, `oidc/{provider}/start`, `oidc/{provider}/callback`, `saml/{org}/metadata`, `saml/{org}/acs` |
| nexus-account | `/v1/me` | profil, `avatar`, `password`, `totp` (enroll, confirm, disable), `recovery-codes`, `passkeys`, `devices`, `sessions`, `subscription`, `export`, `deletion` |
| nexus-account | `/v1/families`, `/v1/organizations` | rodzina (zaproszenia, ustawienia dziecka), organizacje (domena, członkowie, SSO, `browser-policies`) |
| nexus-account | `/v1/browser`, `/oauth2` | `profile-policy` (rodzaj profilu i zasady, ADR-0037), `/oauth2/v4/token` i `/oauth2/v1/userinfo` dla przeglądarki (ADR-0023) |
| nexus-account | `/v1/plans` | limity planów dla usług (ADR-0021) |
| nexus-account | `/.well-known` | `jwks.json`, `openid-configuration` |
| nexus-account | `/v1/sync/command/` | protokół Chromium Sync (protobuf, `application/octet-stream`) |
| nexus-cloud | `/v1/nodes` | drzewo plików, wersje, kosz, przywracanie |
| nexus-cloud | `/v1/uploads` | upload wieloczęściowy |
| nexus-cloud | `/v1/shares`, `/v1/public/shares/{token}` | udostępnianie (hasło linku w nagłówku `X-Share-Password`) |
| nexus-cloud | `/v1/backups` | kopie profilu |
| nexus-copilot | `/v1/assistant` | `conversations`, `messages` (SSE), `providers`, `keys`, `usage`, `documents` |
| update-server | `/service/update2/json` | Omaha 4 |

## Wspólne zasady

- Uwierzytelnianie: `Authorization: Bearer <JWT>`; portal — ciasteczko sesji `__Host-nexus_session` + token CSRF.
- Błędy: `application/problem+json` (RFC 9457) z polami `type`, `title`, `status`, `detail`, `code`, `traceId`.
- Stronicowanie: kursor (`?cursor=&limit=`), odpowiedź `{ items, nextCursor }`.
- Idempotencja operacji tworzących: nagłówek `Idempotency-Key` (24 h w Redis).

## Klienci w przeglądarce

Strony WebUI nie wywołują API. Wywołania wykonuje proces przeglądarki z tokenem konta o zakresie usługi
(ADR-0026).

| Komponent przeglądarki | Konsument OAuth (zakres) | Wywołania |
|---|---|---|
| `NexusSigninPageHandler` | — (logowanie kontem) | `nexus-account` `POST /v1/me/browser-credentials`, potem `/oauth2/v4/token` (IdentityManager) |
| Silnik Sync Chromium | `kSync` (`sync`) | `nexus-account` `/v1/sync/command/` |
| `NexusPolicyService` | `kNexusPolicy` (`account`) | `nexus-account` `GET /v1/browser/profile-policy` |
| `NexusAssistantPageHandler` | `kNexusAssistant` (`assistant`) | `nexus-copilot` `/v1/assistant/*` (SSE) |
| `NexusSidebarPageHandler` | `kNexusCloud` (`cloud`) | `nexus-cloud` `/v1/nodes`, `/v1/folders`, `/v1/uploads` (notatki, kolekcje, pobrania), `/v1/backups` (kopie profilu, ADR-0038, ADR-0040) |
| Updater | — (CUP) | `update-server` `/service/update2/json` |
