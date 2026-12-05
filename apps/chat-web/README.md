<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# chat-web

## Cel
Aplikacja web Nexus Chat (React, TypeScript, Vite) pod adresem `chat.danaco-nexus.pl`. Szkielet łączy się z brokerem WebSocket przez klienta protokołu z katalogu `src/protocol/` i pokazuje stan połączenia. Osadzenie w powłoce `@nexus/design-shell` i pełny interfejs dostarcza osobny krok prac.

## Wymagania
Node.js 26.x i pnpm 12 (obszar roboczy pnpm w korzeniu repozytorium).

## Szybki start
```
pnpm install
pnpm --filter @nexus/chat-web exec vite
```
Serwer deweloperski kieruje `/api/chat/v1` (także WebSocket) na usługę `services/chat-api`.

## Budowa i testy
```
pnpm --filter @nexus/chat-web build        # dist/
pnpm --filter @nexus/chat-web typecheck
pnpm --filter @nexus/chat-web lint
pnpm --filter @nexus/chat-web test
```

## Zmienne środowiska
| Zmienna | Znaczenie | Domyślnie |
|---|---|---|
| `DANACO_NEXUS_2_CHAT_API_ORIGIN` | adres usługi `chat-api` dla serwera deweloperskiego Vite | `http://127.0.0.1:9350` |

## Układ
| Ścieżka | Rola |
|---|---|
| `src/` | kod aplikacji: `main.tsx`, `root.tsx`, `app.tsx`, `gateway-url.ts`, `connection-status.ts` |
| `src/protocol/` | protokół brokera WebSocket: `frames.ts` (typy ramek i stałe), `codec.ts` (kodowanie i kontrola koperty), `client.ts` (klient: `hello`, heartbeat, wznowienie od ostatniego strumienia), `reconnect.ts` (opóźnienia ponownego łączenia), `index.ts` |
| `tests/` | testy vitest aplikacji; `tests/protocol/` — testy protokołu |
| `package.json`, `tsconfig.json`, `vite.config.ts`, `vitest.config.ts` | konfiguracja pakietu `@nexus/chat-web`, kompilatora, budowy i testów |
| `eslint.config.mjs`, `eslint.rules.mjs` | reguły ESLint, w tym limity rozmiaru kodu |

Protokół jest używany wyłącznie przez tę aplikację, więc nie jest osobnym pakietem; po pojawieniu się drugiego konsumenta (klient natywny) należy go przenieść do `packages/chat-protocol`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
