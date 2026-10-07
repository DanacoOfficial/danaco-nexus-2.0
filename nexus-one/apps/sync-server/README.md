# nexus-one/apps/sync-server

## Cel
Serwer protokołu Chromium Sync dla Nexus One (pakiet `@nexus/one-sync-server`): protokół Sync na tokenach Nexus Home, warstwa zgodności tokenów Chromium z OIDC Nexusa, wywołanie wewnętrzne usuwające dane konta i sondy zdrowia. Serwer przechowuje `specifics` jako nieprzezroczyste bajty, a dane wrażliwe przyjmuje wyłącznie zaszyfrowane po stronie klienta.

## Kto korzysta
Przeglądarka Nexus One (`apps/browser`), Nexus Home (usunięcie konta), potok budowy artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `one.02` | tak |
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | pakiet `@nexus/one-sync-server` i konfiguracja budowy | krok `one.02` | tak |
| `drizzle.config.ts` | konfiguracja drizzle-kit (generowanie migracji) | krok `one.02` | tak |
| `vitest.config.ts` | ustawienia testów i pokrycia | krok `one.02` | tak |
| `src/main.ts` | punkt wejścia procesu: migracje, start serwera, zamykanie na sygnał | krok `one.02` | tak |
| `src/bootstrap.ts`, `src/app.module.ts` | złożenie aplikacji Fastify i modułów NestJS | krok `one.02` | tak |
| `src/config/` | konfiguracja ze zmiennych środowiska, walidowana przy starcie | krok `one.02` | tak |
| `src/token-guard/` | weryfikacja access tokenu Nexus Home przez JWKS | krok `one.02` | tak |
| `src/token-bridge/` | warstwa zgodności tokenów Chromium (`/oauth2/v4/token`, `userinfo`, `revoke`) | krok `one.02` | tak |
| `src/protocol/` | format przewodowy protokołu Sync (podzbiór `.proto` Chromium 154) | krok `one.02` | tak |
| `src/sync/` | trasa `POST /v1/sync/command`, `SyncService`, zatwierdzanie i pobieranie encji | krok `one.02` | tak |
| `src/api/` | wywołanie wewnętrzne Nexusa (usunięcie danych Sync konta) | krok `one.02` | tak |
| `src/health/` | sondy `GET /health/live` i `GET /health/ready` | krok `one.02` | tak |
| `src/common/`, `src/database/` | błędy RFC 9457, szyfrowanie pól, logi, limit zapytań, schemat i migracje bazy | krok `one.02` | tak |
| `drizzle/` | migracje SQL bazy Sync i migawki schematu | krok `one.02` | tak |
| `test/` | testy z Testcontainers (PostgreSQL), w tym test „tylko szyfrogramy w bazie” (KS9) | krok `one.02` | tak |
| `dist/`, `coverage/` | wynik budowy i pokrycia; poza repozytorium | `pnpm build`, `pnpm test` | nie |

## Sprzątanie
`dist/` i `coverage/` są ignorowane przez git i można je usunąć w dowolnej chwili. Nowy plik lub katalog dopisuje się do wykazu.
