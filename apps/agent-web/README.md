<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/agent-web/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# agent-web

## Cel
Aplikacja web Nexus Agent (React, TypeScript, Vite) pod adresem `agent.danaco-nexus.pl`, osadzona w powłoce `@nexus/design-shell` (`currentApp="agent"`). Dane pobiera z usługi `services/agent-api` przez trasy `/api/agent/v1/*`, a przebieg pracy agenta odbiera jako strumień SSE `GET /api/agent/v1/runs/<id>/events` przez pakiet `@nexus/agent-sse-client` (wznowienie od `Last-Event-ID`).

## Funkcje
| Widok (fragment adresu) | Zakres |
|---|---|
| `#/` | lista rozmów z agentem od najnowszej, znacznik „pracuje” przy rozmowie z aktywnym przebiegiem, przycisk „Nowa rozmowa” |
| `#/c/<id>` | historia poleceń i odpowiedzi z wczytywaniem starszych, wysłanie polecenia (`POST /runs` z nagłówkiem `Idempotency-Key`), odpowiedź narastająca na żywo, lista działań agenta (narzędzia ze stanem i podsumowaniem), zatrzymanie przebiegu, dopisanie polecenia do trwającego przebiegu, zmiana nazwy i usunięcie rozmowy |

Po zakończeniu przebiegu historia rozmowy jest wczytywana ponownie przez REST. Zdarzenia podagentów (pole `parent_tool_use_id`) nie trafiają do odpowiedzi głównej. Na ekranie węższym niż 48rem widać listę albo rozmowę; link „Rozmowy” wraca do listy.

## Wymagania
Node.js 26.x i pnpm 12 (obszar roboczy pnpm w korzeniu repozytorium).

## Szybki start
```
pnpm install
DANACO_NEXUS_2_AGENT_API_ORIGIN=<adres usługi agent-api> pnpm --filter @nexus/agent-web exec vite
```
Serwer deweloperski kieruje `/api/agent/v1` pod adres ze zmiennej `DANACO_NEXUS_2_AGENT_API_ORIGIN`.

## Budowa i testy
```
pnpm --filter @nexus/agent-web build        # dist/
pnpm --filter @nexus/agent-web typecheck
pnpm --filter @nexus/agent-web lint
pnpm --filter @nexus/agent-web test         # vitest
pnpm --filter @nexus/agent-web test:e2e     # Playwright z mockiem usługi, kontrola axe, zrzuty 1440×900 i 390×844
```

## Zmienne środowiska
| Zmienna | Znaczenie | Domyślnie |
|---|---|---|
| `DANACO_NEXUS_2_AGENT_API_ORIGIN` | adres usługi agent-api dla serwera deweloperskiego Vite | brak; bez zmiennej proxy jest wyłączone |

## Układ
| Ścieżka | Rola |
|---|---|
| `src/main.tsx`, `src/root.tsx`, `src/app.tsx`, `src/app.css` | punkt montowania, powłoka z powiadomieniami, wybór widoku według adresu, style ogólne |
| `src/api/` | klient REST `AgentApi`, typy odpowiedzi, obsługa problemów RFC 9457 |
| `src/state/` | `live-turn.ts` (składanie odpowiedzi ze zdarzeń SSE), hooki `useRunStream` i `useAgentThread` |
| `src/components/` | komponenty interfejsu; każdy w osobnym katalogu z plikami `.tsx`, `.css` i `README.md` |
| `src/route.ts`, `src/session.ts`, `src/api-prefix.ts` | trasy, adres logowania, przedrostek tras usługi |
| `tests/` | testy vitest |
| `e2e/` | testy Playwright: `bff.ts` (mock usługi), `agent.spec.ts` |
| `package.json`, `tsconfig.json`, `vite.config.ts`, `vitest.config.ts`, `playwright.config.ts` | konfiguracja pakietu, kompilatora, budowy i testów |
| `eslint.config.mjs`, `eslint.rules.mjs` | reguły ESLint, w tym limity rozmiaru kodu |

Załączniki z Nexus Cloud (`file_refs`) wymagają wymiany tokenu w usłudze tożsamości i zostaną dodane razem z nią.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
