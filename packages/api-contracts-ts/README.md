<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/api-contracts-ts/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/api-contracts (TypeScript)

## Cel
Biblioteka kontraktów wspólnych dla usług Node: `X-Request-Id`, problem+json (RFC 9457), weryfikacja tokenów i zakresów, token usługi `client_credentials`, lista `x-nexus-clients`, koperta zdarzeń, `Idempotency-Key`, `authenticate()` (ciasteczko sesji albo token klienta natywnego, dokument klientów mobilnych i desktop, rozdział „Tryb tokenowy BFF”) z zestawem zgodności trybu tokenowego, klient API `createClient({transport})` z transportem wstrzykiwanym (podścieżka `@nexus/api-contracts/client` bez zależności od Node), nagłówki wycofania i wzorcowa migracja `event_outbox` oraz `processed_events` (SQL). Moduły odpowiadają pakietowi Python `nexus-api-contracts`. Bez logiki składników.

## Kto korzysta
Backendy aplikacji Nexus 2.0 w Node; potok wydań `nexus-releases` (kontrole jakości).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json`, `tsconfig.json`, `tsconfig.build.json` | opis pakietu i kompilacji | danaco-official | tak |
| `src/` | kod biblioteki; `auth.ts`, `native-token-suite.ts` i `client/` (klient, transport przeglądarkowy, parser SSE) od kroku pakietów kontraktowych klientów natywnych | danaco-official | tak |
| `test/` | testy jednostkowe biblioteki | danaco-official | tak |
| `scripts/sync-contracts.mjs` | dołączenie plików z `contracts/` do pakietu przy budowie | danaco-official | tak |
| `dist/`, `data/` | wynik budowy; poza gitem | `pnpm build` | nie |

## Sprzątanie
Zawartość zarządzana przez git; `dist/` i `data/` odtwarza `pnpm build`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
