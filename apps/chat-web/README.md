<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/chat-web/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.1.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# chat-web

## Cel
Aplikacja web Nexus Chat (React, TypeScript, Vite) pod adresem `chat.danaco-nexus.pl`, osadzona w powłoce `@nexus/design-shell` (`currentApp="chat"`). Dane pobiera z BFF przez trasy `/api/chat/v1/*` z ciasteczkiem sesji, a zdarzenia na żywo odbiera z brokera WebSocket `/api/chat/v1/ws`.

## Funkcje
| Widok (fragment adresu) | Zakres |
|---|---|
| `#/` | lista rozmów od najnowszej wiadomości, licznik nieprzeczytanych, zakładki „Rozmowy” i „Archiwum”, nowa rozmowa albo grupa po dokładnym adresie konta Nexus |
| `#/c/<id>` | historia wiadomości z wczytywaniem starszych, wysyłanie (Enter wysyła, Shift+Enter dodaje wiersz), ponowienie i odrzucenie niewysłanej wiadomości, edycja, usunięcie u siebie i u wszystkich, zgłoszenie wiadomości, wskaźnik pisania, potwierdzenia odczytu, prośba o rozmowę (przyjęcie, odrzucenie, blokada), menu rozmowy (członkowie, zmiana nazwy, wyciszenie na 8 godzin, archiwum, blokada, zgłoszenie, ukrycie, wyjście z grupy, zamknięcie grupy) |
| `#/settings` | potwierdzenia odczytu, widoczność obecności i ostatniej aktywności, wiadomości tylko od kontaktów, lista zablokowanych osób |

Pasek nad treścią pokazuje stan połączenia z brokerem. Po zgubieniu zdarzeń (ramka `resync_required`) lista rozmów i otwarty wątek są wczytywane ponownie przez REST. Odpowiedź 401 przenosi do `/api/chat/v1/auth/login` z powrotem do bieżącego widoku. Na ekranie węższym niż 48rem widać listę albo rozmowę.

## Wymagania
Node.js 26.x i pnpm 12 (obszar roboczy pnpm w korzeniu repozytorium).

## Szybki start
```
pnpm install
DANACO_NEXUS_2_CHAT_API_ORIGIN=<adres BFF> pnpm --filter @nexus/chat-web exec vite
```
Serwer deweloperski kieruje `/api/chat/v1` (także WebSocket) pod adres ze zmiennej `DANACO_NEXUS_2_CHAT_API_ORIGIN`.

## Budowa i testy
```
pnpm --filter @nexus/chat-web build        # dist/
pnpm --filter @nexus/chat-web typecheck
pnpm --filter @nexus/chat-web lint
pnpm --filter @nexus/chat-web test         # vitest
pnpm --filter @nexus/chat-web test:e2e     # Playwright z mockiem BFF i brokera, kontrola axe, zrzuty 1440×900 i 390×844
```

## Zmienne środowiska
| Zmienna | Znaczenie | Domyślnie |
|---|---|---|
| `DANACO_NEXUS_2_CHAT_API_ORIGIN` | adres BFF czatu dla serwera deweloperskiego Vite | brak; bez zmiennej proxy jest wyłączone |

## Układ
| Ścieżka | Rola |
|---|---|
| `src/main.tsx`, `src/root.tsx`, `src/app.tsx`, `src/app.css` | punkt montowania, powłoka z powiadomieniami i połączeniem, wybór widoku według adresu, style ogólne |
| `src/api/` | klient REST `ChatApi`, typy odpowiedzi, obsługa problemów RFC 9457 |
| `src/live/` | `LiveHub`: jedno połączenie z brokerem i rozsyłanie ramek do widoków (`useLive`, `useLiveStatus`, `useFrames`) |
| `src/state/` | reduktory listy rozmów i wątku oraz hooki `useInbox`, `useThread`, `useTyping`, `useMarkRead`, `useConversationActions` |
| `src/components/` | komponenty interfejsu; każdy w osobnym katalogu z plikami `.tsx`, `.css` i `README.md` |
| `src/protocol/` | protokół brokera WebSocket: `frames.ts`, `codec.ts`, `client.ts` (`hello`, heartbeat, wznowienie od ostatniego strumienia), `reconnect.ts`, `index.ts` |
| `src/format.ts`, `src/route.ts`, `src/session.ts`, `src/gateway-url.ts`, `src/connection-status.ts` | formaty dat i nazw, trasy, adres logowania, adres brokera, komunikat o połączeniu |
| `tests/` | testy vitest; `tests/protocol/` — testy protokołu |
| `e2e/` | testy Playwright: `bff.ts` (mock BFF i brokera), `chat.spec.ts` |
| `package.json`, `tsconfig.json`, `vite.config.ts`, `vitest.config.ts`, `playwright.config.ts` | konfiguracja pakietu, kompilatora, budowy i testów |
| `eslint.config.mjs`, `eslint.rules.mjs` | reguły ESLint, w tym limity rozmiaru kodu |

Nazwy osób pochodzą z `/me` i z wyszukiwania po adresie; pozostałe konta mają etykietę „Osoba” ze skrótem identyfikatora do czasu udostępnienia katalogu osób przez usługę tożsamości. Protokół jest używany wyłącznie przez tę aplikację, więc nie jest osobnym pakietem; po pojawieniu się drugiego konsumenta (klient natywny) należy go przenieść do `packages/chat-protocol`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
