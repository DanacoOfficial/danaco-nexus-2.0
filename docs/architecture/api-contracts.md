# Kontrakty API

Źródłem prawdy są dokumenty OpenAPI 3.1 generowane z kodu każdej usługi (`pnpm openapi` → `openapi/openapi.json`)
i publikowane jako artefakt CI. Klienci TypeScript (`openapi-typescript` + `openapi-fetch`) są generowane z tych plików.
Tabela poniżej jest przeglądem — szczegóły schematów wyłącznie w OpenAPI.

| Usługa | Prefiks | Zasoby |
|---|---|---|
| nexus-account | `/v1/auth` | `register`, `verify-email`, `login`, `mfa/totp`, `mfa/passkey/options`, `mfa/passkey/verify`, `mfa/recovery`, `token/refresh`, `logout`, `password/forgot`, `password/reset`, `oidc/{provider}/start`, `oidc/{provider}/callback`, `saml/{org}/metadata`, `saml/{org}/acs` |
| nexus-account | `/v1/me` | profil, `avatar`, `password`, `totp` (enroll, confirm, disable), `recovery-codes`, `passkeys`, `devices`, `sessions`, `subscription`, `export`, `deletion` |
| nexus-account | `/.well-known` | `jwks.json`, `openid-configuration` |
| nexus-account | `/sync/command/` | protokół Chromium Sync (protobuf, `application/octet-stream`) |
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
