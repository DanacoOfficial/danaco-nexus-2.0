<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/cloud-web/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.1.0, 2026-12-10 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# cloud-web

## Cel
Interfejs przeglądarkowy Nexus Cloud (React 19, Vite) w powłoce Nexusa (`@nexus/design-shell`, `currentApp="cloud"`). Moduł obejmuje trzy widoki:
- **Moje pliki**: lista folderu, przesyłanie (przycisk albo przeciągnięcie), nowy folder, zmiana nazwy, przeniesienie do kosza, pobranie pliku albo archiwum ZIP zaznaczonych elementów, udostępnianie linkiem;
- **Kosz**: przywracanie, trwałe usuwanie, opróżnianie;
- **Synchronizacja**: adres serwera, adres WebDAV, login i odnośniki do aplikacji Nextcloud.

Panel boczny pokazuje zajętość miejsca z podziałem na źródła.

Przeglądarka wywołuje wyłącznie trasy `/api/cloud/v1/*` własnego pochodzenia z ciasteczkiem sesji BFF; tokeny nie trafiają do przeglądarki. Odpowiedź 401 przekierowuje na `/api/cloud/v1/auth/login?return_to=<bieżący adres>`.

## Wymagania
Node.js 26.x i pnpm 12 (obszar roboczy pnpm w korzeniu repozytorium). Przed budową trzeba zbudować pakiety `@nexus/design-*` (`dist/`), bo moduł importuje ich wynik budowy.

## Szybki start
```
pnpm install
DANACO_NEXUS_2_CLOUD_API_ORIGIN=http://127.0.0.1:<port BFF> pnpm --filter @nexus/cloud-web dev
```

## Budowa i testy
```
pnpm --filter @nexus/cloud-web typecheck
pnpm --filter @nexus/cloud-web lint
pnpm --filter @nexus/cloud-web test
pnpm --filter @nexus/cloud-web build
pnpm --filter @nexus/cloud-web test:e2e
```
Wynik budowy trafia do `dist/` razem z `theme-boot.js` i ikonami aplikacji z `@nexus/design-brand`.

Testy e2e (`e2e/`, Playwright, Chromium) budują moduł, uruchamiają `vite preview` na porcie 4183 i zastępują trasy `/api/cloud/v1/*` mockiem BFF ze stanem dysku w pamięci (`e2e/bff.ts`; kontekst powłoki z `contracts/fixtures/design/shell-context/valid/free.json`). Scenariusze: folder główny, nowy folder i powrót ścieżką, przesłanie pliku, kosz z przywróceniem, link udostępnienia z hasłem, synchronizacja, ekran telefonu 390 px bez przewijania w poziomie. Kontrola axe obejmuje reguły WCAG 2.0, 2.1 i 2.2 na poziomie AA. Scenariusz „zrzuty” zapisuje zrzuty widoków (1440 × 900 i 390 × 844) w `test-results/` do przeglądu wyglądu.

## Zmienne środowiska
| Zmienna | Znaczenie | Domyślnie |
|---|---|---|
| `DANACO_NEXUS_2_CLOUD_API_ORIGIN` | adres BFF, pod który serwer deweloperski Vite kieruje `/api/cloud/v1` | brak (proxy wyłączone) |

## Widoki i adresy
| Fragment adresu | Widok |
|---|---|
| `#/files`, `#/files/<ścieżka>` | zawartość folderu |
| `#/trash` | kosz |
| `#/sync` | synchronizacja |

## Układ
| Ścieżka | Rola |
|---|---|
| `src/api/` | klient tras `/api/cloud/v1` (`client.ts`), modele odpowiedzi (`types.ts`), problemy RFC 9457 (`problem.ts`) |
| `src/components/<nazwa>/` | komponent z plikami `<nazwa>.tsx`, `<nazwa>.css` i hakami `use-*.ts`; klasy CSS mają przedrostek `<nazwa>-` |
| `src/app.tsx`, `src/root.tsx`, `src/main.tsx` | wybór widoku według adresu, powłoka i powiadomienia, punkt montowania |
| `src/route.ts`, `src/format.ts`, `src/session.ts` | adresy widoków, formatowanie rozmiarów, dat i ścieżek, adres logowania |
| `tests/` | testy vitest (jsdom) klienta API, formatowania i widoków |
| `e2e/`, `playwright.config.ts` | testy e2e Playwright z axe i mock BFF |

## Komponenty
| Komponent | Rola |
|---|---|
| `app-frame` | nawigacja widoków, licznik miejsca, obszar treści `#content` |
| `file-browser` | widok folderu: pasek ścieżki, narzędzia, kolejka przesyłania, tabela, okna |
| `file-toolbar` | przyciski przesyłania, nowego folderu, pobrania i usunięcia |
| `file-table` | tabela plików z zaznaczaniem, otwieraniem folderu, podglądem pliku i działaniami wiersza |
| `file-dialogs` | okna nowego folderu, zmiany nazwy, przeniesienia do kosza i udostępnienia |
| `name-dialog` | okno nazwy z kontrolą znaków `/`, `\`, `.` i `..` oraz długości do 250 znaków |
| `share-dialog`, `share-link` | linki udostępnienia: uprawnienie, hasło (co najmniej 8 znaków), data ważności, kopiowanie, usuwanie |
| `upload-queue` | postęp przesyłania; pliki powyżej 100 MiB idą kawałkami po 10 MiB (`/uploads`) |
| `path-bar` | ścieżka folderu jako nawigacja okruszkowa |
| `quota-meter` | zajętość miejsca i podział według źródeł |
| `trash-view` | kosz |
| `sync-panel` | dane konfiguracji aplikacji synchronizacji |

## Ograniczenia
- Kod QR logowania aplikacji mobilnej nie jest jeszcze rysowany; panel pokazuje adres serwera tekstem.
- Trasy BFF `/api/cloud/v1/auth/*` i `/api/cloud/v1/shell/context` dostarcza etap tożsamości.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
