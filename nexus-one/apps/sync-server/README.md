# nexus-one/apps/sync-server

## Cel
Serwer protokołu Chromium Sync dla Nexus One (pakiet `@nexus/one-sync-server`): protokół Sync na tokenach Nexus Home, warstwa zgodności tokenów Chromium z OIDC Nexusa, wywołanie wewnętrzne usuwające dane konta i sondy zdrowia. Serwer przechowuje `specifics` jako nieprzezroczyste bajty, a dane wrażliwe przyjmuje wyłącznie zaszyfrowane po stronie klienta.

## Kto korzysta
Przeglądarka Nexus One (`apps/browser`), Nexus Home (usunięcie konta), potok budowy artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | pakiet `@nexus/one-sync-server` i konfiguracja budowy | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `drizzle.config.ts` | konfiguracja drizzle-kit (generowanie migracji) | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `vitest.config.ts` | ustawienia testów i pokrycia | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `src/main.ts` | punkt wejścia procesu: migracje, start serwera, zamykanie na sygnał | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `src/bootstrap.ts`, `src/app.module.ts` | złożenie aplikacji Fastify i modułów NestJS | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `src/config/` | konfiguracja ze zmiennych środowiska, walidowana przy starcie | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `src/token-guard/` | weryfikacja access tokenu Nexus Home przez JWKS | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `src/token-bridge/` | warstwa zgodności tokenów Chromium (`/oauth2/v4/token`, `userinfo`, `revoke`) | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `src/protocol/` | format przewodowy protokołu Sync (podzbiór `.proto` Chromium 154) | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `src/sync/` | trasa `POST /v1/sync/command`, `SyncService`, zatwierdzanie i pobieranie encji | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `src/api/` | wywołanie wewnętrzne Nexusa (usunięcie danych Sync konta) | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `src/health/` | sondy `GET /health/live` i `GET /health/ready` | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `src/common/`, `src/database/` | błędy RFC 9457, szyfrowanie pól, logi, limit zapytań, schemat i migracje bazy | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `drizzle/` | migracje SQL bazy Sync i migawki schematu | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `test/` | testy z Testcontainers (PostgreSQL), w tym test „tylko szyfrogramy w bazie” (zapis niezaszyfrowany przez API kończy się kodem 422) | krok „Wydzielenie serwera Sync z nexus-account” | tak |
| `dist/`, `coverage/` | wynik budowy i pokrycia; poza repozytorium | `pnpm build`, `pnpm test` | nie |

## Sprzątanie
`dist/` i `coverage/` są ignorowane przez git i można je usunąć w dowolnej chwili. Nowy plik lub katalog dopisuje się do wykazu.
