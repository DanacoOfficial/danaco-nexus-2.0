# @nexus/api-contracts (TypeScript)

## Cel
Biblioteka kontraktów wspólnych dla usług Node: `X-Request-Id`, problem+json (RFC 9457), weryfikacja tokenów i zakresów, token usługi `client_credentials`, lista `x-nexus-clients`, koperta zdarzeń, `Idempotency-Key`, `authenticate()` (ciasteczko sesji albo token klienta natywnego, dokument klientów mobilnych i desktop, rozdział „Tryb tokenowy BFF”) z zestawem zgodności trybu tokenowego, klient API `createClient({transport})` z transportem wstrzykiwanym (podścieżka `@nexus/api-contracts/client` bez zależności od Node), nagłówki wycofania i wzorcowa migracja `event_outbox` oraz `processed_events` (SQL). Moduły odpowiadają pakietowi Python `nexus-api-contracts`. Bez logiki składników.

## Kto korzysta
Backendy aplikacji Nexus 2.0 w Node; potok wydań `nexus-releases` (kontrole jakości).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | opis pakietu i kompilacji | krok kontraktów wspólnych platformy | tak |
| `src/` | kod biblioteki; `auth.ts`, `native-token-suite.ts` i `client/` (klient, transport przeglądarkowy, parser SSE) od kroku pakietów kontraktowych klientów natywnych | kroki kontraktów wspólnych platformy oraz pakietów kontraktowych klientów natywnych | tak |
| `test/` | testy jednostkowe biblioteki | krok kontraktów wspólnych platformy | tak |
| `scripts/copy-contracts.mjs` | dołączenie plików z `contracts/` do pakietu przy budowie | krok kontraktów wspólnych platformy | tak |
| `dist/`, `data/` | wynik budowy; poza gitem | `pnpm build` | nie |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu; `dist/` i `data/` odtwarza `pnpm build`.
