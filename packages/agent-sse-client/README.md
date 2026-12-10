<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/agent-sse-client/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/agent-sse-client

## Cel
Klient strumienia zdarzeń przebiegu agenta `GET /api/agent/v1/runs/{run_id}/events` (format `text/event-stream`) czytanego przez `fetch`. Jedna ścieżka obsługuje sesję z ciasteczkiem (trasa pośrednicząca BFF) i nagłówek `Authorization` klientów natywnych; `EventSource` nie wysyła tego nagłówka i nie podaje przyczyny zerwania.

| Eksport | Opis |
|---|---|
| `SseParser` | przyrostowy parser formatu `text/event-stream` przy dowolnym podziale na kawałki; `lastEventId` zmienia się dopiero po pełnym zdarzeniu, `retry` przyjmuje wartość pola `retry:` |
| `fetchEventStream(url, options)` | otwiera strumień, wznawia go nagłówkiem `Last-Event-ID` po zerwaniu, ponawia z rosnącym odstępem do limitu; 401, 403 i 404 kończą strumień od razu wywołaniem `onFatal`; zwraca funkcję zatrzymania |
| `SseMessage`, `FetchStreamOptions` | typy zdarzenia i opcji |

## Kto korzysta
Interfejs Agenta w powłoce aplikacji (panel boczny, etap 4.5 planu) i klienci Nexus AI.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `src/sse.ts` | parser i odczyt strumienia | danaco-official | tak |
| `src/index.ts` | eksporty pakietu | danaco-official | tak |
| `tests/sse.test.ts` | vitest: parser, wznowienie `Last-Event-ID`, ponowienia, błędy końcowe | danaco-official | tak |
| `package.json`, `tsconfig*.json`, `vitest.config.ts`, `eslint.config.mjs` | budowa, sprawdzanie typów, testy z progiem pokrycia, lint | danaco-official | tak |

Polecenia: `pnpm --filter @nexus/agent-sse-client test` (próg pokrycia 90% wierszy, funkcji i instrukcji, 85% gałęzi), `typecheck`, `lint`, `build`.

## Sprzątanie
`dist/` i `coverage/` są tworzone przez budowę i ignorowane przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
