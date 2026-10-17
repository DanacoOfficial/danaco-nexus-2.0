# @nexus/api-contracts (TypeScript)

## Cel
Biblioteka kontraktów wspólnych dla usług Node: `X-Request-Id`, problem+json (RFC 9457), weryfikacja tokenów i zakresów, token usługi `client_credentials`, lista `x-nexus-clients`, koperta zdarzeń, `Idempotency-Key`, `authenticate()` (ciasteczko sesji albo token klienta natywnego, r09 rozdz. 5.4) z zestawem zgodności trybu tokenowego, klient API `createClient({transport})` z transportem wstrzykiwanym (podścieżka `@nexus/api-contracts/client` bez zależności od Node), nagłówki wycofania i wzorcowa migracja `event_outbox` oraz `processed_events` (SQL). Moduły odpowiadają pakietowi Python `nexus-api-contracts`. Bez logiki składników.

## Kto korzysta
Backendy aplikacji Nexus 2.0 w Node; potok wydań `nexus-releases` (kontrole jakości).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | opis pakietu i kompilacji | krok `platforma.K01` | tak |
| `src/` | kod biblioteki; `auth.ts`, `native-token-suite.ts` i `client/` (klient, transport przeglądarkowy, parser SSE) od kroku `r09.14` | kroki `platforma.K01`, `r09.14` | tak |
| `test/` | testy jednostkowe biblioteki | krok `platforma.K01` | tak |
| `scripts/copy-contracts.mjs` | dołączenie plików z `contracts/` do pakietu przy budowie | krok `platforma.K01` | tak |
| `dist/`, `data/` | wynik budowy; poza gitem | `pnpm build` | nie |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu; `dist/` i `data/` odtwarza `pnpm build`.
