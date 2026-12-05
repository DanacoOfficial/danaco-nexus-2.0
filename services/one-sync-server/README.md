<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           services/one-sync-server/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# one-sync-server

## Cel

Serwer protokołu Chromium Sync dla przeglądarki Nexus One (pakiet `@nexus/one-sync-server`, NestJS na Fastify):
protokół Sync na tokenach Nexus Home, warstwa zgodności tokenów Chromium z OIDC Nexusa, wywołanie wewnętrzne
usuwające dane konta i sondy zdrowia. Serwer przechowuje `specifics` jako nieprzezroczyste bajty, a dane wrażliwe
przyjmuje wyłącznie zaszyfrowane po stronie klienta.

## Trasy

| Trasa | Przeznaczenie |
|---|---|
| `POST /v1/sync/command` | protokół Chromium Sync (protobuf, `Content-Type: application/octet-stream`) |
| `POST /oauth2/v4/token`, `POST /o/oauth2/revoke`, `GET /oauth2/v1/userinfo` | warstwa zgodności tokenów Chromium (trasy narzucone przez klienta Chromium) |
| `POST /internal/accounts/:sub/delete` | usunięcie danych Sync konta; nagłówek `X-Nexus-One-Secret` |
| `GET /health/live`, `GET /health/ready` | sondy zdrowia |

## Wymagania

Node 26, pnpm 12, PostgreSQL 16 lub nowszy. Testy uruchamiają PostgreSQL w kontenerze (Testcontainers; podman albo Docker).

## Szybki start

Z korzenia repozytorium:

```bash
pnpm install --frozen-lockfile
pnpm --filter @nexus/one-sync-server build
export DANACO_NEXUS_2_ONE_SYNC_DATABASE_URL=postgres://użytkownik@127.0.0.1:5432/nexus_one_sync
export DANACO_NEXUS_2_ONE_SYNC_MIGRATIONS_DIR="$PWD/databases/migrations/one"
# pozostałe zmienne: deploy/one/env.example
node services/one-sync-server/dist/main.js
```

## Polecenia budowy i testów

| Polecenie | Działanie |
|---|---|
| `pnpm --filter @nexus/one-sync-server build` | kompilacja do `dist/` |
| `pnpm --filter @nexus/one-sync-server test` | testy z pokryciem (próg 95%), PostgreSQL w kontenerze |
| `pnpm --filter @nexus/one-sync-server typecheck` | kontrola typów |
| `pnpm --filter @nexus/one-sync-server db:generate` | generowanie migracji do `databases/migrations/one/` |
| `deploy/one/build-sync-server.sh <katalog>` | artefakt wdrożeniowy (dist, migracje, zależności produkcyjne) |

## Zmienne środowiska

Pełny wzór z opisami: `deploy/one/env.example`. Wymagane: `DANACO_NEXUS_2_ONE_SYNC_DATABASE_URL`, `DANACO_NEXUS_2_DATA_ENCRYPTION_KEYS`
(`kid:base64`, klucz AES-256), `DANACO_NEXUS_2_ISSUER`, `DANACO_NEXUS_2_ONE_SYNC_SECRET_FILE` (plik z sekretem min. 32 znaki).
Opcjonalne: `HOST` (domyślnie `127.0.0.1`), `PORT` (8080), `LOG_LEVEL` (`info`), `DATABASE_POOL_MAX` (20),
`SYNC_POLL_INTERVAL_SECONDS` (120), `DANACO_NEXUS_2_JWKS_URL`, `DANACO_NEXUS_2_TOKEN_URL`, `DANACO_NEXUS_2_USERINFO_URL`, `DANACO_NEXUS_2_REVOKE_URL`,
`DANACO_NEXUS_2_CLIENT_ID` (`nexus-one-desktop`), `DANACO_NEXUS_2_ONE_SYNC_MIGRATIONS_DIR` (domyślnie `drizzle/` obok `dist/`).

## Układ katalogu

| Plik/katalog | Rola |
|---|---|
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | pakiet i konfiguracja budowy |
| `drizzle.config.ts` | konfiguracja drizzle-kit (migracje w `databases/migrations/one/`) |
| `vitest.config.ts` | ustawienia testów i pokrycia |
| `eslint.config.mjs`, `eslint.rules.mjs`, `.prettierrc.json`, `.prettierignore` | reguły stylu, rozmiaru plików i granic warstw |
| `src/main.ts` | punkt wejścia procesu: migracje, start serwera, zamykanie na sygnał |
| `src/bootstrap.ts`, `src/app.module.ts` | złożenie aplikacji Fastify i modułów NestJS |
| `src/config/` | konfiguracja ze zmiennych środowiska, walidowana przy starcie |
| `src/token-guard/` | weryfikacja access tokenu Nexus Home przez JWKS |
| `src/token-bridge/` | warstwa zgodności tokenów Chromium |
| `src/protocol/` | format przewodowy protokołu Sync (podzbiór `.proto` Chromium 154) |
| `src/sync/` | obsługa `POST /v1/sync/command`, zatwierdzanie i pobieranie encji |
| `src/api/` | wywołanie wewnętrzne (usunięcie danych Sync konta) |
| `src/health/` | sondy zdrowia |
| `src/common/`, `src/database/` | błędy RFC 9457, szyfrowanie pól, logi, limit zapytań, schemat i migracje bazy |
| `tests/` | testy z PostgreSQL w kontenerze, w tym test „tylko szyfrogramy w bazie” (zapis niezaszyfrowany przez API kończy się kodem 422) |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
