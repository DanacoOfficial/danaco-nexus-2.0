<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/adr/0008-design-system-and-navigation.md -->
<!-- Responsibility:   Documents 0008-design-system-and-navigation.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# System projektowy i nawigacja między aplikacjami

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Temat | Jeden pakiet tokenów W3C DTCG i komponentów (React oraz Lit dla WebUI Nexus One), motywy, znak i warianty na aplikację, powłoka Nexus Home (przełącznik aplikacji, konto, powiadomienia, wyszukiwarka), wspólne adresy, WCAG 2.2 AA, scalenie trzech obecnych systemów projektowych |
| Warstwa | fundament |
| Składnik wykonawczy | `design` — repozytorium `nexus-design/kod` (pakiety `@nexus/design-*`) |
| Dokumenty bazowe (wiążące) | `docs/architecture/product-vision.md`; rozstrzygnięcia wiążące 2026-10-04 (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”); `docs/architecture/design.md`, plan wykonawczy `design` (poza repozytorium); `docs/architecture/overview.md`, rozdział „System projektowy, powłoka i rejestr aplikacji”; `docs/architecture/ecosystem-structure.md`, rozdziały od „Ścieżki użytkownika” do „Nazewnictwo”; `docs/architecture/home.md`, rozdział „Panel startowy i rejestr aplikacji”; `docs/architecture/one.md`, rozdział „Wymagania dla powłoki `nexus-design` — nawigacja z Nexus One” |
| Rola dokumentu | jedno rozwiązanie gotowe do wdrożenia: rozstrzyga sprzeczności między plikami składników w sprawach powłoki, uzupełnia brakujące elementy (wyszukiwarka, licznik powiadomień, tryb `teaser` slotu, WebUI Nexus One, jednolity schemat kontekstu powłoki) i podaje kolejność wdrożenia z nakładem |
| Stan kodu | odczyt 2026-10-04: `nexus-ai` `main` `1166b63a`, `nexus-one-1`, `nexus-mail/nexus-mail`, `danaco-nexus-pl` (tylko odczyt) |
| Data | 2026-10-04 |

Hierarchia źródeł: `docs/architecture/product-vision.md` — rozstrzygnięcia wiążące 2026-10-04 — `docs/architecture/design.md` — ten dokument. Stan ujednolicenia innych plików — rozdział „Stan ujednolicenia innych plików”.

## Spis treści

1. Rozstrzygnięcia w skrócie
2. Stan wyjściowy: trzy systemy projektowe
3. Decyzje projektowe z uzasadnieniem
4. Architektura pakietów i tokenów
5. Powłoka Nexus Home — kontrakt
6. Adresy aplikacji — decyzja właściciela
7. Znaki i warianty na aplikację
8. Dostępność WCAG 2.2 AA jako kontrola jakości
9. Kroki wdrożenia, kryteria i nakład
10. Wpływ na aplikacje i usługi
11. Niezgodności w innych plikach do poprawy
12. Ryzyka
13. Sprawy do decyzji właściciela

---

## 1. Rozstrzygnięcia w skrócie

| Sprawa | Rozstrzygnięcie |
|---|---|
| Jeden system | repozytorium `nexus-design`, 9 pakietów `@nexus/design-*` (lista zamknięta, rozdział „Pakiety (lista zamknięta)”); źródło wartości wyłącznie w tokenach W3C DTCG 2025, wszystko inne generowane (CSS, JS, JSON, nagłówek Chromium, preset Tailwind 4) |
| Scalenie trzech systemów | wartości z Nexus AI (produkcja publiczna i witryna, księga marki), mechanizmy z Nexus One (DTCG 2025, Style Dictionary 5, `data-theme`, Lit, wyjście Chromium, testy kontrastu) i z Nexus Mail (test ról motywów, zerowanie ruchu w tokenach, zakres formatów znaku: BIMI, Android adaptive, iOS) |
| Zmienne CSS | jeden przedrostek `--nx-`; warstwy zgodności `compat/nexus-ai.css` i `compat/nexus-mail.css` do wersji 2.0.0 |
| Motywy | tokeny `light`, `dark`, `amoled`; preferencja konta `theme` ∈ {`system`, `light`, `dark`}, domyślnie `system`; `amoled` wyłącznie jako ustawienie urządzenia (Nexus One, klienci natywni); `midnight` wygaszony |
| Komponenty | React 19 (`@nexus/design-react`) i Lit 3 (`@nexus/design-lit`) o jednym API i tych samych nazwach stanów; Lit w wariancie `webui` dla WebUI Chromium |
| Powłoka | `@nexus/design-shell`, kierunek „kafel i obszary”: pasek 56 px, kafel Nexus otwiera panel „Twoje aplikacje” (Nexus Home + 10 aplikacji z etykietą obszaru) i sekcję „Nexus Premium” |
| Dane powłoki | wyłącznie z BFF aplikacji gospodarza, ta sama ścieżka we wszystkich wariantach adresów: `GET /api/<id>/v1/shell/context`, `PATCH /api/<id>/v1/shell/preferences`, `POST /api/<id>/v1/auth/logout`, `GET /api/<id>/v1/shell/avatar`, od wersji 1.1 `GET /api/<id>/v1/shell/suggest`; przeglądarka nie widzi tokenów, powłoka nie robi żądań między pochodzeniami |
| Kontekst powłoki | jeden schemat `ShellContext` w wersji 1 (rozdział „Schemat `ShellContext` v1 (jedyny)”) — scala dziś rozbieżne kształty z `docs/architecture/design.md`, rozdział „Powłoka nawigacji — kontrakt” i `docs/architecture/home.md` (trasa `GET /api/home/v1/shell/context`) |
| Wyszukiwarka | pole Nexus Search w pasku każdej aplikacji (rola `combobox`), skróty `/` i Ctrl/Cmd+K należą do powłoki; wstępny filtr `app:<bieżąca>`; podpowiedzi przez BFF gospodarza (bez CORS); tryb `>` dla poleceń aplikacji (zastępuje własny Ctrl+K palety Nexus AI) |
| Powiadomienia | dzwonek z licznikiem `unread_count` z kontekstu powłoki, odświeżany co 60 s przy widocznej karcie; na żywo tylko w Nexus Home (SSE własnego pochodzenia) i w Nexus One (proces przeglądarki); centrum powiadomień w Nexus Home |
| Free bez AI | element `shell.bar.agent` i działania w slotach istnieją w DOM wyłącznie przy `plan=premium` i usłudze w `services`; w Free najwyżej zaślepka `teaser` ze statycznym tekstem z deklaracji aplikacji, zdarzenia lejka tylko do API tej aplikacji |
| Adresy | **decyzja właściciela**; rekomendacja: poddomeny `<id>.danaco-nexus.pl`, wystawca OIDC i witryna na `danaco-nexus.pl` bez zmiany; przy wyborze ścieżek warunek minimalny: Nexus Password i Nexus Wallet na osobnych poddomenach (rozdział „Adresy aplikacji — decyzja właściciela”) |
| Znaki | rodzina na wspólnym kaflu (superelipsa n = 4,6, kreska 12 j.), gradient według rodziny barw, glif według aplikacji; Premium jako kafel Night z glifem w Aurora |
| Dostępność | WCAG 2.2 AA jako testy kontroli jakości `nexus-design` i każdej aplikacji (axe, Playwright, `pa11y-ci`), 0 naruszeń `serious`/`critical` |
| Nakład | 98 osobodni w składniku `design` (88,5 z plan wykonawczy `design` (poza repozytorium) + 9,5 z tego rozwiązania) oraz 0,5 osobodnia w `home`; kroki w repozytoriach aplikacji liczone w ich planach (rozdział „Kroki wdrożenia, kryteria i nakład”) |

## 2. Stan wyjściowy: trzy systemy projektowe

Odczyt kodu (szczegółowy inwentarz: `docs/architecture/design.md`, rozdział „Inwentarz trzech obecnych systemów (i kopii w witrynie)”):

| Cecha | Nexus AI | Nexus One (linia 1) | Nexus Mail | Witryna |
|---|---|---|---|---|
| Źródło tokenów | `nexus-ai/design-tokens/*.json` (9 plików), `build.py` | `nexus-one-1/nexus-design-system/packages/tokens` (Style Dictionary 5) | `nexus-mail/nexus-mail/packages/design-system/tokens` (Style Dictionary 5) | kopia `src/style/tokens.css` z Nexus AI (`narzedzia/zasoby.sh`) |
| Przedrostek, liczba zmiennych | brak, 339 | `--nx-`, 295 | `--nm-`, 396 | brak, 339 |
| Motyw | klasa `.dark`, domyślnie ciemny | `data-theme`, 4 motywy | `data-theme`, 4 motywy | klasa `.dark` |
| Komponenty | React 19, 28 w `frontend/src/ui` + powłoka `frontend/src/shell` (`ModuleNav.tsx`, `Paleta.tsx`, `PasekKontaProbnego.tsx`, `BezPolaczenia.tsx`) | Lit 3: `packages/lit/src` (`button`, `card`, `dialog`, `feedback`, `menu`, `side-panel`, `tabs`, `text-field`, `toast`, `toggles`), React odpowiedniki | komponenty dziedzinowe poczty (`MessageList`, `Avatar`) | komponenty Astro |
| Test kontrastu | brak maszynowego | `contrast.test.ts` WCAG 2.2 AA we wszystkich motywach | `themes.test.ts` | Lighthouse |
| Publikacja | brak (kopia plików) | brak (obszar roboczy pnpm) | brak (`"private": true`) | — |
| Użycie | 1865 odwołań `var(--…)` w 74 plikach | WebUI przeglądarki **nie importuje** pakietu — wartości przepisane w `resources/*/*.css.ts`; C++ przez `nexus_theme_tokens.h` | `apps/web` (Next.js 16, Tailwind 4), `account-center`, `admin`, `mobile` | 9 plików |

Wnioski dla rozwiązania:
- żaden z trzech systemów nie jest publikowany — nie ma odbiorców zewnętrznych, więc zmiana nazw kosztuje tylko migrację czterech repozytoriów, a nie zgodność publiczną;
- Nexus One ma jedyne komponenty Lit (konieczne w WebUI Chromium) i jedyny generator nagłówka C++ — te mechanizmy muszą przejść bez zmian;
- Nexus AI ma jedyne wartości obecne na produkcji publicznej i jedyną powłokę z paskiem modułów, paletą poleceń (`ui/CommandPalette.tsx`, Ctrl/Cmd+K w w. 312) i obsługą trybu offline — to wzorzec powłoki;
- obecny service worker Nexus AI ma `scope: "/"` i `navigateFallback: "/index.html"` (`frontend/vite.config.ts` w. 47 i 134) — przy wspólnym hoście przechwytywałby nawigacje innych aplikacji (argument w rozdziale „Adresy aplikacji — decyzja właściciela”).

Co przechodzi, co wydzielić, co zbudować, co wygasić (pełna tabela ścieżek: `docs/architecture/design.md`, rozdział „Przechodzi / wydzielić / zbudować / wygasić”):

| Działanie | Zakres |
|---|---|
| Przechodzi | tokeny Nexus AI (konwersja do DTCG 2025), generator i testy kontrastu Nexus One, komponenty Lit i React Nexus One, 26 komponentów `frontend/src/ui` Nexus AI, geometria znaku `packages/brand` Nexus One, zakres formatów znaku Nexus Mail, kroje, ikony, galeria i Storybook |
| Wydzielić | `frontend/src/theme.ts` — `@nexus/design-shell/theme`; algorytm `podzialPaska` z `shell/ModuleNav.tsx` — `@nexus/design-shell/core/layout.ts`; widoki logowania z `portal/strony/Konto.tsx` w. 187–440 i `account-center/.../security-panel.tsx` — `@nexus/design-react/auth` (tylko warstwa prezentacji); tryby palety z `shell/Paleta.tsx` (`>`, `@`, `#`, `?`) — pole wyszukiwania powłoki (tylko tryb `>`) |
| Zbudować od nowa | `@nexus/design-shell` (React i Lit), `@nexus/design-tailwind`, warstwy zgodności, codemody, 8 nowych znaków aplikacji, znaki Premium i 9 usług, schemat `ShellContext` v1, rejestr npm `danaco-nexus-npm` (Verdaccio, krok platformy) |
| Wygasić | `nexus-ai/design-tokens` z `build.py`, `nexus-one/nexus-design-system`, `nexus-mail/packages/{design-system,brand}`, kopia `tokens.css` w witrynie, motyw `midnight`, klasa `.dark`, klucz `localStorage` `motyw` |

## 3. Decyzje projektowe z uzasadnieniem

Decyzje od „Wartości tokenów z Nexus AI; mechanizmy z Nexus One i Mail” do „Wpis `ShellApp` = pola rejestru `docs/architecture/overview.md`” przejęte z `docs/architecture/design.md`, rozdział „Rejestr decyzji przyjętych w zadaniu” obowiązują bez zmian (wartości, przedrostek, motywy, rejestr npm, kierunek powłoki, BFF, jeden kod motywu). Ten dokument dodaje i rozstrzyga:

| Nr | Decyzja | Uzasadnienie | Odrzucone warianty |
|---|---|---|---|
| Decyzja 1 | Jeden schemat `ShellContext` v1 w `nexus-platform/contracts/shell-context.schema.json` (rozdział „Schemat `ShellContext` v1 (jedyny)”): `user` bez `sub`, pełne wpisy `apps[]` (pola rejestru + stan konta), `links` z kluczami `home`, `profile`, `security`, `devices`, `billing`, `help`, `support`, `notifications`, `premium`, `logout`; pola `paid_state`, `upgrade_to`, `extensions`, `unread_count`, `degraded`; bez `limits` | dziś `docs/architecture/home.md` (trasa `GET /api/home/v1/shell/context`) i `docs/architecture/design.md`, rozdział „Powłoka nawigacji — kontrakt” opisują dwa różne kształty (`picture` / `picture_url`, `account` / `profile`, `apps` z samym stanem / z polami rejestru); powłoka w pamięci podręcznej offline potrzebuje nazw i adresów aplikacji, więc wpis musi być pełny; `sub` w przeglądarce jest zbędny (BFF zna go z sesji); `limits` czytają API aplikacji z uprawnień, nie powłoka | dwa schematy (Home i inne BFF) — test kontraktowy nie mógłby być jeden |
| R2 | Wpisy `status=planned` w przełączniku aplikacji | pozycja „Wkrótce” albo pominięcie | **rozstrzygnięte 04.10.2026:** pominięcie — przełącznik i panel startowy pokazują wyłącznie produkty wydane (`docs/architecture/home.md`, sprawa „Kafelki aplikacji Free w stanie `planned` w panelu”) |
| Decyzja 3 | Skróty Ctrl/Cmd+K i `/` należą do powłoki we wszystkich aplikacjach; polecenia aplikacji dostępne w tym samym polu po znaku `>` przez właściwość `commands` | WCAG 3.2.3 (spójna nawigacja); dziś Ctrl/Cmd+K otwiera paletę Nexus AI (`ui/CommandPalette.tsx` w. 312), a wymaganie Search (`docs/architecture/search.md`, rozdział „Cel i miejsce w ekosystemie”) przypisuje Ctrl+K wyszukiwaniu — jeden skrót nie może znaczyć dwóch rzeczy | osobny skrót palety aplikacji (Ctrl+Shift+K koliduje z konsolą Firefoksa); paleta bez skrótu (utrata funkcji) |
| Decyzja 4 | Skrót jednoklawiszowy `/` można wyłączyć preferencją konta `shared_preferences.single_key_shortcuts` (bool, domyślnie `true`) | WCAG 2.1.4 (skróty jednoznakowe — wyłączenie albo zmiana przez użytkownika); preferencja dotyczy wszystkich aplikacji, więc należy do `shared_preferences` (zasada podziału `docs/architecture/home.md`, rozdział „Synchronizacja ustawień”) | ustawienie w każdej aplikacji osobno |
| R5 | Podpowiedzi wyszukiwania przez BFF gospodarza: `GET /api/<id>/v1/shell/suggest?q=&app=` — `GET /api/search/v1/internal/accounts/{sub}/suggest?q=&app=` (zakres `nexus.search.internal`); komponent pola w `@nexus/design-shell`, nie `SearchBox` z `@nexus/search-ui` | zasada BFF: przeglądarka bez tokenów i bez żądań między pochodzeniami; `@nexus/search-ui` w powłoce odwróciłoby zależność (fundament zależny od aplikacji Free); brak potrzeby rozszerzania `connect-src` i CORS w Search | wywołanie `/suggest` Search z przeglądarki z `Authorization: Bearer` — wymaga tokenu w przeglądarce, sprzeczne z `docs/architecture/design.md`, rozdział „Bezpieczeństwo i limity” |
| Decyzja 6 | Licznik powiadomień: `unread_count` w kontekście; powłoka pobiera kontekst ponownie co 60 s, gdy karta jest widoczna, i przy powrocie do karty; Nexus Home i Nexus One podają licznik na żywo właściwością `unreadCount` | brak nowej trasy w 20 BFF; natychmiastowość zapewnia Web Push (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”); opóźnienie licznika ≤ 120 s (60 s pamięci BFF + 60 s odpytywania) jest akceptowalne dla plakietki | SSE `/api/home/v1/notifications/stream` z każdej aplikacji (między pochodzeniami, z tokenem) — sprzeczne z rozstrzygnięciem „Podpowiedzi wyszukiwania przez BFF gospodarza”; pośredniczenie SSE w każdym BFF — 20 długich połączeń na konto |
| Decyzja 7 | `ExtensionSlot` ma trzy tryby: aktywny (Premium, działanie w `context.extensions`), `teaser` (Free, deklaracja aplikacji z `free_behavior: teaser`), brak węzła (`hidden`) | `docs/architecture/ecosystem-structure.md`, rozdział „Zachowanie” (w rozdziale „Punkty rozszerzeń Premium w aplikacjach Free”) wymaga zaślepki `teaser` (23 działania), a `docs/architecture/design.md`, rozdział „Komponent slotu punktów rozszerzeń” opisuje tylko tryb aktywny i pusty; zaślepka korzysta wyłącznie z deklaracji własnego repozytorium (`extensions/premium.json`), więc nie ujawnia działań Premium i nie zawiera kodu AI | zaślepki pisane w każdej aplikacji osobno (10 implementacji tych samych zdarzeń lejka) |
| Decyzja 8 | Nexus One (WebUI) używa `<nexus-shell>` z Lit i własnego źródła danych `MojoShellDataSource` (interfejs `ShellDataSource` z `@nexus/design-shell/core`); proces przeglądarki pobiera `GET /api/one/v1/shell/context` tokenem klienta `nexus-one-desktop` (odbiorca `nexus-one`), serwis `nexus-one` składa odpowiedź z `GET /api/home/v1/internal/accounts/{sub}/shell-context` | WebUI nie ma sieci (ADR-0026 Nexus One), dane podaje proces przeglądarki przez Mojo; ta sama reguła „aplikacja wystawia `GET /api/<id>/v1/shell/context`” obowiązuje także One, różni się tylko uwierzytelnienie (token klienta natywnego zamiast ciasteczka BFF) | osobny statyczny rejestr w pakiecie `nexus-design` (wymaganie `docs/architecture/one.md`, rozdział „Wymagania dla powłoki `nexus-design` — nawigacja z Nexus One”) — rejestr należy do `nexus-home`, `nexus-design` nie zna listy aplikacji |
| Decyzja 9 | Klienci natywni (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”; Capacitor 8, Tauri 2) używają `createShellDataSource({ currentApp, fetch: nativeFetch })` z mostu `@nexus/native`; `GET /api/home/v1/shell/context` przyjmuje obok ciasteczka sesji BFF token klienta natywnego Nexus Home | jeden kod powłoki web we wszystkich nośnikach (rekomendacja rozstrzygnięcia „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”, `docs/architecture/overview.md`, rozdział „Klienci natywni”); opcja `fetch` istnieje już w `ShellDataSource` | osobna powłoka natywna |
| Decyzja 10 | `links.premium` = `{home}/premium?from=shell`; zaślepka `teaser` prowadzi do `{home}/premium?from=<extension_id>`; `upgrade_url` problemów 402 wskazuje tę samą ofertę | zalogowany kupuje w Nexus Home bez zmiany pochodzenia; parametr `from` mierzy punkt ekosystemu w lejku (rozstrzygnięcie „Cennik i lejek”, `docs/architecture/design.md`, decyzja „`links.premium` = `{home}/premium?from=shell`”, `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”) | oferta na witrynie z parametrem aplikacji — druga ścieżka zakupu dla zalogowanych |
| Decyzja 11 | Menu konta: imię, adres, odznaka z nazwą planu (`docs/architecture/overview.md`, załącznik „Oferta, ceny i limity planów”), Profil, Bezpieczeństwo, Urządzenia, Plan i płatności, Motyw, Pomoc, Zgłoś problem, Wyloguj; „Pomoc” i „Zgłoś problem” zawsze na tych samych pozycjach | WCAG 3.2.6 (spójna pomoc); wymaganie rozstrzygnięcia „Wsparcie i eksploatacja” („Zgłoś problem” w menu konta, `docs/architecture/ecosystem-structure.md`, przepływ „Chat, Nexus Home, witryna → wsparcie”); nazwy planów z `docs/architecture/ecosystem-structure.md`, rozdział „Nazewnictwo” | — |
| Decyzja 12 | W przełączniku nie ma pozycji „Notatki”; kafel Nexus Calendar ma opis „Kalendarz, zadania i notatki” | `docs/architecture/ecosystem-structure.md`, rozdział „Struktura docelowa” (rozstrzygnięcie Nexus Notes); skrót w przełączniku sugerowałby osobną aplikację | skrót „Notatki” w przełączniku |
| Decyzja 13 | Kroje podawane z pochodzenia każdej aplikacji (`font-src 'self'`), podzbiór łaciński z polskimi znakami | przy poddomenach przeglądarka i tak oddziela pamięć podręczną pochodzeń; jeden wspólny host krojów wymagałby `font-src` z innym hostem i CORS; koszt: ok. 120 kB `woff2` pobierane raz na aplikację | wspólny host `zasoby.danaco-nexus.pl` |

## 4. Architektura pakietów i tokenów

### 4.1 Pakiety (lista zamknięta)

| Pakiet | Zawartość | Odbiorcy |
|---|---|---|
| `@nexus/design-tokens` | źródła DTCG 2025: `tokens/base/*.json`, `tokens/themes/{light,dark,amoled}.json`, `tokens/brand/*.json`; wyjścia `css/tokens.css`, `css/themes/*.css`, `css/compat/nexus-ai.css`, `css/compat/nexus-mail.css`, `js` + `.d.ts`, `json/tokens.resolved.json`, `chromium/nexus_theme_tokens.h`, `chromium/nexus_tokens.css`; warunkowo (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) `native/tokens.js` | wszystkie interfejsy, witryna, Nexus One |
| `@nexus/design-tailwind` | `theme.css` dla Tailwind 4 (`@theme inline` mapuje `--color-*`, `--spacing-*`, `--radius-*`, `--font-*` na `--nx-*`; `@custom-variant dark ([data-theme=dark] &, [data-theme=amoled] &)`) | aplikacje na Tailwind 4 (Nexus Mail, Nexus AI) |
| `@nexus/design-fonts` | Inter Variable, Figtree 500/700, Cascadia Code; podzbiory łaciński + łaciński rozszerzony A; `fonts.css` z `font-display: swap`; licencje OFL | wszystkie interfejsy |
| `@nexus/design-icons` | siatka 24, obrys 2 j., `currentColor`; `svg/`, `sprite.svg`, `react`, `lit` (`nx-icon`), `icons.json` | wszystkie interfejsy |
| `@nexus/design-styles` | CSS komponentów niezależny od biblioteki, `CSSStyleSheet` do `adoptedStyleSheets` | `@nexus/design-lit`, WebUI |
| `@nexus/design-react` | komponenty React 19; podścieżka `/auth` (ekrany logowania i MFA, tylko prezentacja) | interfejsy React |
| `@nexus/design-lit` | elementy `nx-*` (parytet z React bez `/auth`); `webui/nexus-lit.webui.js` z Lit jako importem zewnętrznym `//resources/lit/v3_0/lit.rollup.js` | WebUI Nexus One, interfejsy bez React |
| `@nexus/design-shell` | `/core` (źródło danych, pamięć podręczna, `reportProblem`, `bannerPropsFromProblem`, `isExtensionVisible`, układ paska), `/theme` (jedyny kod motywu), `/react` (`<NexusShell>`, banery, `ExtensionSlot`, `ExtensionResultPanel`), `/element` (`<nexus-shell>` i odpowiedniki `nx-*`), `/theme-boot.js`, `/messages/pl.json` | każda aplikacja z interfejsem, `@nexus/preferences-client` |
| `@nexus/design-brand` | znaki 22 identyfikatorów (Nexus, Home, Premium, 10 aplikacji, 9 usług), `icons/app/<id>.svg`, `manifest.json`; rastry (ok. 40 MB) tylko w katalogu wersji rejestru składników | interfejsy, witryna, budowy natywne |

Nowa podścieżka względem `docs/architecture/design.md`, rozdział „Wykaz nazw pakietów npm”: `@nexus/design-shell/messages/pl.json` (słownik tekstów powłoki do konwersji na GRIT w Nexus One, rozstrzygnięcie „Nexus One (WebUI) używa `<nexus-shell>` z Lit”). Lista 9 pakietów się nie zmienia.

```mermaid
flowchart LR
  T["@nexus/design-tokens"] --> TW["@nexus/design-tailwind"]
  T --> ST["@nexus/design-styles"]
  F["@nexus/design-fonts"]
  I["@nexus/design-icons"]
  ST --> L["@nexus/design-lit"]
  T --> R["@nexus/design-react"]
  I --> R
  I --> L
  R --> SH["@nexus/design-shell"]
  L --> SH
  B["@nexus/design-brand"] --> SH
  SH --> PC["@nexus/preferences-client (nexus-home)"]
  SH -.->|"nigdy"| AG["@nexus/agent-embed (nexus-agent)"]
```

Zależność `@nexus/design-shell → @nexus/agent*` jest zakazana testem (`rg -n "@nexus/agent" packages/shell` = 0). Panel Agenta ładuje aplikacja dynamicznie po zdarzeniu `nexus-agent-open`, tylko w Premium.

### 4.2 Warstwy tokenów i nazewnictwo

| Warstwa | Plik źródłowy | Przykład tokenu (ścieżka DTCG) | Zmienna CSS | Kto używa |
|---|---|---|---|---|
| Prymitywy | `tokens/base/color.json` | `color.primary.600` = `#754DF7` (OKLCH w `$extensions.pl.danaco.oklch`) | `--nx-color-primary-600` | wyłącznie warstwa semantyczna i znaki |
| Role semantyczne | `tokens/themes/<motyw>.json` | `role.fg`, `role.surface`, `role.accent-text`, `role.line-control`, `role.danger`, `role.danger-soft` | `--nx-fg`, `--nx-surface`, `--nx-accent-text`, `--nx-line-control`, `--nx-danger` | komponenty i aplikacje |
| Typografia | `tokens/base/typography.json` | `text-style.body`, `text-style.h1`, `text-style.overline` | `--nx-text-body-size`, `--nx-text-body-line` … | komponenty, aplikacje |
| Odstępy, promienie, warstwy | `tokens/base/{space,radius,layer}.json` | `space.4` = 16 px (klucz × 4 px), `radius.md` = 10 px, `layer.shell` = 250 | `--nx-space-4`, `--nx-radius-md`, `--nx-layer-shell` | wszystkie |
| Ruch | `tokens/base/motion.json` | `motion.duration.base` = 200 ms, `motion.ease.standard` | `--nx-duration-base`, `--nx-ease-standard` | zerowane przy `prefers-reduced-motion: reduce` i `[data-reduced-motion]` |
| Elewacja i efekty | `tokens/base/elevation.json` | `elevation.floating`, `effect.glow-premium` | `--nx-elevation-floating`, `--nx-effect-glow-premium` | `glow-premium` tylko w elementach Premium |
| Marka | `tokens/brand/*.json` | `brand.aurora`, `brand.family.communication` | `--nx-brand-aurora` | znaki i kafel Nexus; nigdy pod tekstem |
| Powłoka | `tokens/base/shell.json` | `shell.height` = 56 px, `shell.panel-width` = 360 px | `--nx-shell-height`, `--nx-shell-panel-width` | `@nexus/design-shell`, `scroll-padding-top` aplikacji |

Reguły kontroli jakości `nexus-design`: 0 literałów koloru w `packages/{styles,react,lit,shell}/src` (`rg -n "#[0-9a-fA-F]{3,8}\b"` = 0); każda rola istnieje w każdym motywie (test ról z Nexus Mail); każda para z `contrast-pairs.ts` spełnia próg w `light`, `dark`, `amoled`.

### 4.3 Mechanizm motywu

| Element | Jedyne miejsce |
|---|---|
| Kod: `applyTheme`, `resolveTheme`, `applyReducedMotion`, nasłuch `prefers-color-scheme`, `data-theme` na `<html>`, `meta[name=theme-color]` | `nexus-design/packages/shell/src/theme.ts` — `@nexus/design-shell/theme` |
| Skrypt przed pierwszym malowaniem | `@nexus/design-shell/theme-boot.js` (plik zewnętrzny, zgodny z `script-src 'self'`); czyta `localStorage["nexus:preferences"]`, przy błędzie `system` |
| Zapis i synchronizacja między kartami | `@nexus/preferences-client` (`nexus-home`): `BroadcastChannel('nexus-preferences')`, ponowny eksport `applyTheme` |
| Preferencja konta | `shared_preferences.theme` ∈ {`system`, `light`, `dark`} w `nexus_home`; zdarzenie `home.preferences.changed` |
| Wariant urządzenia `amoled` | lokalne ustawienie „ekran OLED” w Nexus One i klientach natywnych; stosowany, gdy preferencja daje ciemny wygląd |

Przy poddomenach `localStorage` jest osobny na pochodzenie; spójność między aplikacjami daje preferencja konta w kontekście powłoki (po pierwszym pobraniu kontekstu każda aplikacja zapisuje `nexus:preferences` lokalnie). Migracja: wartość `motyw` z dzisiejszego `frontend/src/theme.ts` przejmuje jednorazowo `preferences-client`; konta bez preferencji dostają `dark` (dzisiejsza wartość domyślna, `docs/architecture/home.md`, rozdział „Odwzorowanie `ustawienia_konta` i `portal_users.company` przy migracji”), żeby klient nie zobaczył zmiany wyglądu.

## 5. Powłoka Nexus Home — kontrakt

### 5.1 Układ paska

Kolejność od lewej (identyczna w każdej aplikacji; test migawki drzewa dostępności):

| Nr | Element | Zachowanie | Wąski ekran (< 768 px) |
|---|---|---|---|
| 1 | „Przejdź do treści” | pierwszy fokus; Enter przenosi fokus do `#content` (`mainId`) | jak szeroki |
| 2 | kafel Nexus (sygnet Nexus Home w Aurora) | `aria-haspopup="dialog"`, `aria-expanded`; otwiera panel aplikacji | jak szeroki |
| 3 | znak i nazwa bieżącej aplikacji | `icon` i `product_name` z rejestru; odnośnik do korzenia aplikacji | sam znak |
| 4 | pole Nexus Search | rozdział „Wyszukiwarka w pasku” | przycisk otwierający pole na całą szerokość |
| 5 | slot `actions` | maks. 3 przyciski aplikacji | w menu „Więcej” (algorytm `podzialPaska` z `ModuleNav.tsx`) |
| 6 | `shell.bar.agent` | tylko `plan=premium` ∧ `"agent" ∈ services`; w Free brak węzła | jak szeroki |
| 7 | powiadomienia | dzwonek z licznikiem `unread_count`; przejście do `links.notifications` | jak szeroki |
| 8 | konto | awatar lub inicjały; menu z rozstrzygnięcia „Menu konta” | jak szeroki |
| — | pod paskiem | baner 402/429 (`PremiumRequiredBanner`, `PlanLimitBanner`) w regionie `role="status"` | jak szeroki |

Panel aplikacji: okno `role="dialog"` „Twoje aplikacje”; ≥ 768 px — panel 360 px pod paskiem z siatką 3 kolumn; < 768 px — arkusz na całą wysokość z listą. Sekcja „Twoje aplikacje”: Nexus Home i 10 aplikacji Free z etykietą obszaru (`category`) i opisem (`summary`). Sekcja „Nexus Premium”: konto bez usług — jedna pozycja „Nexus Premium — Agent Nexus i 8 usług” do `links.premium`; konto z usługami — pozycje `kind=premium` w stanie `available`. Kolejność: `position` konta, a bez niej `order` rejestru. Bieżąca aplikacja: `aria-current="page"`.

### 5.2 Schemat `ShellContext` v1 (jedyny)

Plik: `nexus-platform/contracts/shell-context.schema.json` (JSON Schema 2020-12, kontrakt `design.shell`). Tę samą odpowiedź zwraca `GET /api/home/v1/shell/context`, `GET /api/home/v1/internal/accounts/{sub}/shell-context` i każdy `GET /api/<id>/v1/shell/context`.

| Pole | Typ | Wymagane | Źródło (składa Nexus Home) | Uwagi |
|---|---|---|---|---|
| `context_version` | `1` | tak | stała | zmiana = wersja główna `@nexus/design-shell` |
| `user.name` | napis | tak | `GET /api/identity/v1/me` | — |
| `user.email` | napis | tak | jak wyżej | nie trafia do pamięci podręcznej przeglądarki |
| `user.email_verified` | bool | tak | jak wyżej | — |
| `user.initials` | napis (1–2 znaki) | tak | wyliczane przez Home | — |
| `user.picture_url` | ścieżka względna albo `null` | tak | `account_profile` | zawsze `/api/<id>/v1/shell/avatar` pochodzenia aplikacji; nazwa `picture` wycofana |
| `plan` | `free` \| `premium` | tak | `GET /api/billing/v1/entitlements/{sub}` | reguła schematu: `plan=premium ⇒ active=true` |
| `active` | bool | tak | jak wyżej | powłoka nie rozgałęzia na nim logiki |
| `tier` | napis | tak | jak wyżej | na przykład `free`, `osobisty`, `pro`, `zespol` |
| `org_id` | UUID albo `null` | tak | jak wyżej | — |
| `paid_state` | `none` \| `active` \| `grace` | tak | jak wyżej | stan baneru płatności |
| `upgrade_to` | kod planu albo `null` | tak | katalog planów (`plans.upgrade_to`) | propozycja w banerach limitów |
| `services` | lista identyfikatorów usług Premium | tak | uprawnienia | jedyne źródło widoczności elementów Premium |
| `registry_version` | napis `<RRRRMMDD>-<GGMMSS>-<commit 8>` | tak | `registry/apps.json` | klucz unieważnienia pamięci podręcznej |
| `apps[]` | `ShellApp` (niżej) | tak | rejestr + stan konta | pełne wpisy; `hidden` pominięte |
| `extensions[]` | `{id, point, service, label, icon, action{method, path, kind}}` | tak | `registry/extensions.json` filtrowane po `services` | konto Free: pusta lista |
| `preferences` | `{version, theme, reduced_motion, language, time_zone, start_app, date_format, week_start, single_key_shortcuts}` | tak | `shared_preferences` | `version` do `If-Match` |
| `unread_count` | liczba albo `null` | tak | moduł `notifications` w `nexus-home` (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | `null` = licznik ukryty |
| `links` | `{home, profile, security, devices, billing, help, support, notifications, premium, logout}` | tak | konfiguracja etapu (`urls.<etap>.json`) | `logout` zawsze `/api/<id>/v1/auth/logout` gospodarza; `premium` z parametrem `z=<id gospodarza>` |
| `degraded` | lista z {`billing`, `notifications`, `registry`} | tak (może być pusta) | Home | przy `billing` powłoka nie pokazuje odznaki planu |

`ShellApp`: `id`, `product_name`, `kind` (`home`/`free`/`premium`), `category`, `summary`, `url` (tylko `https:`), `icon` (`app-<id>`), `plan`, `order`, `status` (`available`/`planned`), `state` (`available`/`locked`/`maintenance`), `maintenance_message` (napis albo `null`), `position`, `pinned`.

Przykład — konto Free w Nexus Calendar (wariant poddomen):

```json
{
  "context_version": 1,
  "user": { "name": "Jan Kowalski", "email": "jan@nexus.mail.pl", "email_verified": true, "initials": "JK", "picture_url": null },
  "plan": "free", "active": true, "tier": "free", "org_id": null,
  "paid_state": "none", "upgrade_to": "standard", "services": [],
  "registry_version": "20261210-091500-5e6f7a8b",
  "apps": [
    { "id": "home", "product_name": "Nexus Home", "kind": "home", "category": "Tożsamość", "summary": "Konto, profil i ustawienia", "url": "https://home.danaco-nexus.pl/", "icon": "app-home", "plan": "free", "order": 0, "status": "available", "state": "available", "maintenance_message": null, "position": 0, "pinned": true },
    { "id": "calendar", "product_name": "Nexus Calendar", "kind": "free", "category": "Organizacja", "summary": "Kalendarz, zadania i notatki", "url": "https://calendar.danaco-nexus.pl/", "icon": "app-calendar", "plan": "free", "order": 50, "status": "available", "state": "available", "maintenance_message": null, "position": 4, "pinned": false },
    { "id": "photos", "product_name": "Nexus Photos", "kind": "free", "category": "Zdjęcia", "summary": "Zdjęcia i albumy", "url": "https://photos.danaco-nexus.pl/", "icon": "app-photos", "plan": "free", "order": 40, "status": "planned", "state": "available", "maintenance_message": null, "position": 3, "pinned": false }
  ],
  "extensions": [],
  "preferences": { "version": 7, "theme": "system", "reduced_motion": false, "language": "pl", "time_zone": "Europe/Warsaw", "start_app": "home", "date_format": "dd.mm.rrrr", "week_start": 1, "single_key_shortcuts": true },
  "unread_count": 2,
  "links": { "home": "https://home.danaco-nexus.pl/", "profile": "https://home.danaco-nexus.pl/account", "security": "https://home.danaco-nexus.pl/security", "devices": "https://home.danaco-nexus.pl/devices", "billing": "https://home.danaco-nexus.pl/billing", "help": "danaco-nexus.pl/help/calendar", "support": "https://home.danaco-nexus.pl/support?from=calendar", "notifications": "https://home.danaco-nexus.pl/notifications", "premium": "https://home.danaco-nexus.pl/premium?from=shell", "logout": "/api/calendar/v1/auth/logout" },
  "degraded": []
}
```

Test kontraktowy (kontrola jakości każdego repozytorium z interfejsem, kontrakt `design.shell`): odpowiedź BFF waliduje się schematem; odrzucane są `plan=premium` z `active=false`, `url` inny niż `https:`, pole `sub`, pole `org`, pole `picture`, niepusta lista `extensions` przy pustym `services`.

### 5.3 Trasy BFF wymagane w każdej aplikacji z interfejsem

Wszystkie na pochodzeniu aplikacji, z ciasteczkiem `__Host-nexus_<id>_session`, błędy RFC 9457. Implementacja: pomocnik w `nexus-api-contracts` (Python) / `@nexus/api-contracts` (TypeScript) z `nexus-platform` — aplikacja dopisuje cztery wiersze trasowania, nie własną logikę.

| Metoda i trasa | Przekazanie do | Zakres tokenu usługi | Pamięć podręczna BFF | Błędy |
|---|---|---|---|---|
| `GET /api/<id>/v1/shell/context` | `GET /api/home/v1/internal/accounts/{sub}/shell-context` | `nexus.home.internal` (klient `nexus-<id>-service`) | 60 s; unieważnienie po `billing.entitlements.changed`, `home.preferences.changed` dla `sub` (jeśli aplikacja subskrybuje szynę) | 401 `wymagane-logowanie`; 503 przy niedostępnym Home — powłoka stan `offline` z pamięci podręcznej |
| `PATCH /api/<id>/v1/shell/preferences` | `PATCH /api/home/v1/internal/accounts/{sub}/preferences` | `nexus.home.internal` | unieważnia kontekst | 412 (`If-Match`), 422 dla kluczy innych niż `theme`, `reduced_motion` |
| `POST /api/<id>/v1/auth/logout` | sesja BFF + wylogowanie u dostawcy (`logout_url` w odpowiedzi) | — | czyści | — |
| `GET /api/<id>/v1/shell/avatar` | `GET /api/home/v1/internal/accounts/{sub}/avatar` | `nexus.home.internal` | `Cache-Control: private, max-age=3600` | 404 — inicjały |
| `GET /api/<id>/v1/shell/suggest?q=&app=` (od powłoki 1.1) | `GET /api/search/v1/internal/accounts/{sub}/suggest?q=&app=` | `nexus.search.internal` | brak | 429 `zbyt-wiele-zadan` (limit 10/s na sesję); 503 — pole działa bez podpowiedzi |

Ochrona CSRF dla `PATCH` i `POST`: nagłówek `X-Nexus-Request: 1` i kontrola `Origin` = pochodzenie aplikacji (obowiązkowe przy poddomenach, bo `SameSite` nie chroni między poddomenami tej samej witryny).

### 5.4 Właściwości, źródło danych i zdarzenia DOM

Właściwości `<NexusShell>` / `<nexus-shell>` i opcje `createShellDataSource` — bez zmian względem `docs/architecture/design.md`, rozdział „Powłoka nawigacji — kontrakt”, z dodatkami:

| Właściwość React | Atrybut Lit | Typ | Znaczenie |
|---|---|---|---|
| `commands` | — (właściwość) | `ShellCommand[]` = `{ id, label, keywords?, shortcut?, run() }` | polecenia aplikacji widoczne w polu wyszukiwania po znaku `>` (rozstrzygnięcie „Skróty Ctrl/Cmd+K i `/` należą do powłoki”) |
| `suggestUrl` | `suggest-url` | ścieżka albo `null` | domyślnie `` `/api/${currentApp}/v1/shell/suggest` `` od 1.1; `null` = pole bez podpowiedzi (wersja 1.0) |
| `searchShortcut` | `search-shortcut` | napis | domyślnie `/`; ignorowany, gdy `preferences.single_key_shortcuts = false`; Ctrl/Cmd+K zawsze aktywny |

Interfejs `ShellDataSource` (eksport `@nexus/design-shell/core`, implementują: `createShellDataSource` dla web, `MojoShellDataSource` w `nexus-one`, źródło natywne w rozstrzygnięciu „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”): `loadContext(): Promise<ShellContext>`, `savePreferences(patch): Promise<Preferences>`, `suggest?(q, app): Promise<Suggestion[]>`, `subscribe(listener): () => void`.

Zdarzenia DOM (`CustomEvent`, `bubbles`, `composed`) — 11 z `docs/architecture/design.md`, rozdział „Powłoka nawigacji — kontrakt” bez zmian (`nexus-app-switch`, `nexus-search-submit`, `nexus-notifications-open`, `nexus-account-action`, `nexus-theme-change`, `nexus-premium-upgrade`, `nexus-premium-dismiss`, `nexus-agent-open`, `nexus-extension-invoke`, `nexus-session-expired`, `nexus-shell-error`) oraz:

| Zdarzenie | `detail` | Anulowalne | Kiedy | Zachowanie domyślne |
|---|---|---|---|---|
| `nexus-search-select` | `{ app, deep_link, kind }` | tak | wybór podpowiedzi | `location.assign(new URL(deep_link, apps[id=app].url))` — adres bezwzględny składany z rejestru (`docs/architecture/search.md`, decyzja „`deep_link` względny wobec korzenia aplikacji”) |
| `nexus-command-run` | `{ id }` | tak | wybór polecenia `>` | `commands[id].run()` |
| `nexus-extension-teaser` | `{ extensionId, point, event: "viewed" \| "activated" }` | tak (tylko `activated`) | wyświetlenie zaślepki (raz na sesję karty i działanie) i kliknięcie | `POST /api/<currentApp>/v1/premium-extension-events` z `{ extension_id, kind: event, surface, session_id }` (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”); po `activated` przejście do `{home}/premium?from=<extensionId>` |
| `nexus-account-action` (rozszerzenie) | `action` ∈ dotychczasowe + `billing`, `support` | tak | pozycje „Plan i płatności”, „Zgłoś problem” | przejście do `links.billing`, `links.support` |

Zdarzenia na szynie (rozstrzygnięcie „Wspólne dane i synchronizacja”): `nexus-design` nie publikuje ani nie konsumuje — nie ma procesu serwerowego. Zdarzenia lejka `<id>.premium_extension.viewed` / `.activated` publikuje serwer aplikacji gospodarza po trasie `premium-extension-events` (rozstrzygnięcie wiążące „Punkty Premium w aplikacjach Free”).

### 5.5 Wyszukiwarka w pasku

| Element | Ustalenie |
|---|---|
| Komponent | pole `role="combobox"` z listą `role="listbox"`, `aria-activedescendant`, `aria-expanded`; komunikat liczby wyników w `nx-announcer` |
| Skróty | `/` (wyłączalny, rozstrzygnięcie „Skrót jednoklawiszowy `/` można wyłączyć preferencją”) i Ctrl/Cmd+K — fokus w polu; Esc zamyka listę, drugi Esc zwraca fokus; skróty nieaktywne, gdy fokus jest w polu edycji |
| Filtr wstępny | znacznik `app:<bieżąca>` przed tekstem, usuwany klawiszem Backspace przy pustym polu; Nexus Home i Nexus Search bez filtra |
| Podpowiedzi (1.1) | od 2 znaków, opóźnienie 150 ms, `GET /api/<id>/v1/shell/suggest`; maks. 8 pozycji: ikona aplikacji, tytuł, rodzaj; cel ≤ 300 ms (pomiar w E2E kroku „Osadzenie w powłoce i w Nexus One” planu `search`) |
| Enter | przejście do `apps[id=search].url + "?q=" + q + "&app=" + currentApp` (zdarzenie `nexus-search-submit`) |
| Tryb `>` | lista `commands` gospodarza filtrowana lokalnie; bez żądań sieciowych |
| Free bez AI | podpowiedzi to wyniki indeksu bez modeli; działanie `search.box.ask_agent` istnieje tylko jako slot Premium w Nexus Search |
| Offline | pole aktywne, Enter wyłączony z opisem „Wyszukiwanie wymaga połączenia z internetem”, tryb `>` działa |

### 5.6 Powiadomienia

| Gospodarz | Źródło licznika | Odświeżanie |
|---|---|---|
| Nexus Home | SSE `/api/home/v1/notifications/stream` (własne pochodzenie) — właściwość `unreadCount` | na żywo |
| Nexus One (WebUI) | proces przeglądarki: SSE `/api/home/v1/notifications/stream` tokenem przeglądarki (krok „Centrum powiadomień w przeglądarce” planu `one`) — Mojo — `unreadCount` | na żywo |
| pozostałe aplikacje | `unread_count` z kontekstu | co 60 s przy widocznej karcie (`visibilitychange`), opóźnienie ≤ 120 s |
| natywne (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | jak web; powiadomienia systemowe przez FCM/APNs (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) | jak web |

Trasy centrum mają prefiks składnika `home`: `/api/home/v1/notifications/*` (rozstrzygnięcie wiążące „Prefiks tras”; `docs/architecture/ecosystem-structure.md`, pozycja „trasy centrum powiadomień” w rozdziale „Stan ujednolicenia plików”). Powłoka nie wywołuje ich bezpośrednio poza Nexus Home.

### 5.7 Punkty Premium w powłoce

| Stan | `shell.bar.agent` | `ExtensionSlot` z deklaracją `free_behavior: hidden` | `ExtensionSlot` z deklaracją `free_behavior: teaser` |
|---|---|---|---|
| Free, Personal Standard, konto próbne, niepotwierdzone, plan wygasły | brak węzła | brak potomków (`childElementCount = 0`) | `PremiumTeaser`: przycisk drugorzędny z tekstem z `title_key` deklaracji i odznaką „Premium”, `data-testid` = `trigger` punktu; zdarzenia lejka do własnego API; 0 żądań do usług Premium |
| plan z AI (także łaska, anulowany do końca okresu, członek organizacji Business) | przycisk 40 × 40 px „Agent Nexus” | działania z `context.extensions` dla punktu | działania z `context.extensions` |

Nowa właściwość `ExtensionSlot` / `nx-extension-slot`: `declaration` (wpis działania z `extensions/premium.json` aplikacji, importowany przy budowie jako JSON). Test kontroli jakości: dla konta Free w scenariuszu generowanym z deklaracji (kontrakt aplikacji Free, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”) rejestr żądań Playwright ma 0 żądań do pochodzeń warstwy Premium.

### 5.8 Nexus One i klienci natywni

| Nośnik | Komponent | Źródło danych | Teksty | Nawigacja |
|---|---|---|---|---|
| WebUI Nexus One (`newtab`, `sidebar`) | `<nexus-shell>` i `nx-*` z `nexus-lit.webui.js`; tokeny z `nexus_tokens.css` | `MojoShellDataSource` (`nexus-one/nexus/browser/resources/shared/shell_data_source.ts`) — handler C++ — `GET /api/one/v1/shell/context` tokenem `nexus-one-desktop` | `@nexus/design-shell/messages/pl.json` — `nexus_strings.grd` skryptem budowy (`update-translations.py`) | zdarzenie `nexus-app-switch` anulowane, otwarcie karty przez Mojo |
| Pamięć rejestru One | ostatni kontekst w profilu przeglądarki + `registry/apps.json` z kanału ekosystemu `test`, kopiowany przy budowie skryptem `nexus-one/tools/pobierz-nexus-design.sh` (sprawdzenie SHA-256) | — | — | nowa karta bez sieci w budżecie FCP 300 ms (decyzja architektoniczna Nexus One o nowej karcie) |
| Ramka przeglądarki (C++) | `nexus_theme_tokens.h` z wersji `nexus-design` przypiętej w `components.lock.json` | — | — | — |
| Aplikacja „Nexus” (Capacitor 8), „Nexus na komputer” (Tauri 2) | `<NexusShell>` React | `createShellDataSource({ currentApp, fetch: nativeFetch })`, most `@nexus/native` | jak web | nawigacja wewnątrz powłoki natywnej (moduły) |

## 6. Adresy aplikacji — decyzja właściciela

Rozstrzygnięcie wiążące „Poddomeny czy ścieżki dla aplikacji”: **decyzja właściciela**. Niezależnie od wyniku (wiążące): witryna, wystawca OIDC (`danaco-nexus.pl`) i ekran `/zaloguj*` na `danaco-nexus.pl`; API każdej aplikacji pod `/api/<id>/v1/`; powłoka ma ten sam `contextUrl` w każdym wariancie; adresy pochodzą wyłącznie z `urls.<etap>.json` budowy głównej; przedsionek składnika `<id>.przedsionek.danaco-nexus.pl`; usługi Premium w wariancie ścieżek pod `/<id>/`, nie `/premium/<id>/` (kolizja ze stronami usług witryny).

| Kryterium | Poddomeny `<id>.danaco-nexus.pl` (rekomendacja) | Ścieżki `danaco-nexus.pl/<id>/` |
|---|---|---|
| Izolacja | pochodzenie na aplikację: XSS w Mail, Chat albo One nie sięga ciasteczek, `localStorage` ani IndexedDB Password i Wallet | jedno pochodzenie dla 20 aplikacji i witryny; ciasteczka `__Host-` wszystkich BFF w każdym żądaniu |
| Service worker, PWA | własny SW `scope: "/"` i własna PWA z ikoną z `@nexus/design-brand` | SW Nexus AI (`scope: "/"`, `navigateFallback`) do przebudowy na `/ai/`; jedna wspólna pamięć Cache API |
| CSP | polityka na aplikację, `connect-src 'self'` + pochodzenia usług Premium z punktów tej aplikacji | jedna polityka obejmująca API wszystkich aplikacji |
| CSRF | obowiązkowe `Origin` + `X-Nexus-Request` (już w kontrakcie) | jak wyżej (jedna witryna) |
| Caddy, DNS, certyfikaty | blok na host; rekordy A/AAAA na aplikację i etap (`<id>.`, `<id>.test.`) albo wieloznaczny; HTTP-01 na nazwę | jeden blok, 20 przedrostków interfejsu obok tras witryny |
| Stan dziś | `mail.` i `cloud.danaco-nexus.pl` działają; `test.` i `api.` też | `danaco-nexus.pl` podaje dziś aplikację Nexus AI |
| Kod aplikacji | bez różnicy (prefiks API unikalny) | bez różnicy |
| Odwracalność po wydaniu publicznym | praktycznie nieodwracalne (PWA, `redirect_uris`, zakładki) | jak wyżej |

Rekomendacja: **poddomeny**. Ekosystem łączy aplikacje o skrajnie różnym profilu ryzyka (Password i Wallet obok aplikacji z treścią od osób trzecich), a tylko osobne pochodzenia dają izolację niezależną od braku błędów XSS w 20 repozytoriach. Koszt jest jednorazowy: rekordy DNS (właściciel), certyfikaty, kontrola `Origin` w każdym API zmieniającym.

Warunek minimalny przy wyborze ścieżek: Nexus Password (`password.danaco-nexus.pl`) i Nexus Wallet (`wallet.danaco-nexus.pl`) na osobnych poddomenach (wymaganie bezpieczeństwa: osobne pochodzenie przeglądarki dla sejfu haseł i portfela). Pozostałe aplikacje mogą wtedy leżeć pod ścieżkami.

Adresy przy poddomenach:

| Co | Produkcja | Przedsionek ekosystemu | Przedsionek składnika |
|---|---|---|---|
| Witryna, wystawca OIDC, `/zaloguj*` | `danaco-nexus.pl/` | `https://test.danaco-nexus.pl/` | — |
| Nexus Home | `https://home.danaco-nexus.pl/` | `https://home.test.danaco-nexus.pl/` | `https://home.przedsionek.danaco-nexus.pl/` |
| Aplikacja Free, usługa Premium | `https://<id>.danaco-nexus.pl/` | `https://<id>.test.danaco-nexus.pl/` | `https://<id>.przedsionek.danaco-nexus.pl/` |
| Dokumentacja komponentów | — (bez wystawienia publicznego) | — | `https://design.przedsionek.danaco-nexus.pl/` (`X-Robots-Tag: noindex`) |
| Przekierowania 301/308 | `app.danaco-nexus.pl/*`, ścieżki interfejsu `api.danaco-nexus.pl/*`, dzisiejsze ścieżki modułów `danaco-nexus.pl/<moduł>` — nowe hosty (mapa w `nexus-platform/migracje`, rozstrzygnięcie „Start bez migracji danych z Nexusa 1.0”) | — | — |

Termin: decyzja przed dniem 60 harmonogramu (`docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”, sprawa „Adresy aplikacji: poddomeny czy ścieżki”) — od niej zależą `redirect_uris` klientów w `nexus-identity`, pliki `urls.production.json` i `urls.preview.json`, bloki Caddy i mapa przekierowań.

## 7. Znaki i warianty na aplikację

Rodzina (szczegóły geometrii: `docs/architecture/design.md`, rozdział „Znaki: warianty na Nexus Home, 10 aplikacji i Nexus Premium”): kafel superelipsa n = 4,6, siatka 96 j., kreska 12 j., zakończenia półkoliste, napis Figtree „nexus” Bold + nazwa produktu Medium.

| Rodzina barw | Aplikacje | Gradient 135° | Glif |
|---|---|---|---|
| Konto | Nexus Home | Aurora `#FF8A5B` — `#F2528F` — `#7B5CFF` — `#3BA7FF` | łuk „n” + punkt (istnieje) |
| Komunikacja | Mail, Chat | `#E5603A` — `#D63A78` — `#9E3FD0` | Mail: dwa łuki „m” (istnieje, ADR-0013); Chat: łuk z ogonkiem dymka |
| Internet | One, Search | Laguna `#16DDAB` — `#12A4C9` — `#1761FF` — `#5932FF` | One: pierścień + satelita (istnieje, decyzja architektoniczna Nexus One „Laguna”); Search: pierścień z trzonkiem |
| Dane | Cloud, Photos | `#0A6FC2` — `#2C8FE8` — `#4F6BF0` | zarys chmury z dwóch łuków; horyzont w kadrze |
| Organizacja | Calendar, Contacts | `#0B7A5C` — `#13996F` — `#2F8F3A` | spięta kartka; punkt nad łukiem odwróconym |
| Bezpieczeństwo | Password | `#2A2540` — `#4928A5` | kabłąk nad prostokątem |
| Finanse | Wallet | `#8C5A06` — `#B07A12` — `#7A4300` | klapka nad prostokątem |
| Premium | Nexus Premium, Agent Nexus, 8 usług | kafel Night `#15131A` — `#2A2540`, glif w Aurora | Premium: łuk „n” bez punktu; Agent Nexus: punkt z poświatą; usługi według tej samej reguły |

Warunki akceptacji (kryteria maszynowe kroku „`@nexus/design-brand`”): biały glif ≥ 3:1 na każdym przystanku gradientu (WCAG 1.4.11; przy Laguna — cień glifu `brand.glyph-shadow` zamiast zmiany zatwierdzonego gradientu); rozpoznawalność przy 16 px sprawdzana planszą 512/64/32/16 px na tle jasnym i ciemnym, akceptowaną przez właściciela przed generowaniem rastrów; `manifest.json` z kompletem plików dla 22 identyfikatorów.

## 8. Dostępność WCAG 2.2 AA jako kontrola jakości

Pełna tabela kryteriów: `docs/architecture/design.md`, rozdział „Dostępność WCAG 2.2 AA — kryteria jako testy kontroli jakości” (obowiązuje bez zmian). Uzupełnienia z tego rozwiązania:

| Kryterium | Wymaganie | Test | Próg |
|---|---|---|---|
| 2.1.4 Skróty jednoznakowe | `/` wyłączalny preferencją `single_key_shortcuts`; nieaktywny w polach edycji | Playwright: przy `single_key_shortcuts=false` klawisz `/` nie przenosi fokusu; w `textarea` nie przenosi nigdy | zielony |
| 4.1.2, 1.3.1 Combobox wyszukiwania | rola `combobox`, `aria-expanded`, `aria-controls`, `aria-activedescendant` | axe + test jednostkowy React i Lit | 0 naruszeń |
| 4.1.3 Komunikaty o stanie | liczba podpowiedzi i stan „Bez połączenia” w `aria-live` | test tekstu w `[aria-live]` | zielony |
| 2.4.11 Fokus niezasłonięty | `scroll-padding-top: var(--nx-shell-height)` | Playwright: `getBoundingClientRect().top >= 56` dla każdego elementu z fokusem | 0 zasłoniętych |
| 3.2.3, 3.2.6 Spójność | ta sama kolejność paska i menu konta (z „Pomoc” i „Zgłoś problem”) we wszystkich aplikacjach | migawka drzewa dostępności powłoki w każdej aplikacji na przedsionku ekosystemu; różnica tylko `current-app` | 0 różnic |
| 1.4.11 Zaślepka `teaser` | odznaka „Premium” nie jest jedynym nośnikiem informacji; tekst przycisku mówi, co odblokowuje | migawka renderu + axe | 0 |

Narzędzia: `@axe-core/playwright`, Playwright, `pa11y-ci` na trasach z pola `web.accessibility_paths` manifestu każdego składnika, Lighthouse (dostępność 100) dla witryny i Nexus Home. Progi: `nexus-design` — 0 naruszeń `serious`, `critical`, `moderate`; aplikacje — 0 `serious`, `critical` na liście tras; WebUI Nexus One — `test/e2e/a11y-webui.mjs` 0 naruszeń.

## 9. Kroki wdrożenia, kryteria i nakład

Kroki, zależności i kryteria ukończenia prowadzi plan wykonawczy `design` (poza repozytorium) (kroki od „Repozytorium `nexus-design/kod` z szablonu” do „Menu konta”, **98 osd**); kroki tego rozwiązania są w nim od „Schemat `ShellContext` v1” do „Menu konta”. Dni — harmonogram plan wykonawczy `overview` (poza repozytorium), wariant zalecany.

| Etap | Kroki planu | Zakres | Osd | Dni |
|---|---|---|---|---|
| 1. Fundament pakietów | kroki od „Repozytorium `nexus-design/kod` z szablonu” do „`@nexus/design-fonts`, `@nexus/design-icons`” | repozytorium z szablonu, tokeny DTCG 2025, warstwy zgodności, codemody, preset Tailwind, kroje, ikony | 13,5 | 17–35,5 |
| 2. Komponenty | kroki od „`@nexus/design-styles` + `@nexus/design-react`” do „Komponenty ekranów logowania i MFA” | React, Lit z wariantem `webui`, `/auth` | 23 | 24–43,5 |
| 3. Znaki | krok „`@nexus/design-brand`” | 22 znaki, `icons/app/<id>.svg`, rastry po akceptacji | 10 | 22–32 |
| 4. Powłoka 1.0 | kroki „@nexus/design-shell”, „Schemat `ShellContext` v1” (rozstrzygnięcie „Jeden schemat ShellContext v1”), „Tryb `teaser` `ExtensionSlot` / `nx-extension-slot`” (rozstrzygnięcie „ExtensionSlot ma trzy tryby”) i „Menu konta” (rozstrzygnięcie „Menu konta”) | powłoka React i Lit na kontraktach kroków „`nexus-platform/contracts/`” i „Schemat rejestru aplikacji” planu `platforma` i atrapie BFF | 16 | 35,5–57,5 |
| 5. Wydanie 1.0 | kroki „Dokumentacja” i „Wydanie 1.0.0” | dokumentacja, regresja wizualna, dostępność, wydanie 1.0.0 | 6 | 55,5–61,5 |
| 6. Migracje aplikacji | kroki od „Migracja witryny” do „Migracja Nexus One” oraz „Eksport `@nexus/design-shell/messages/pl.json`” (słownik powłoki i `MojoShellDataSource`, rozstrzygnięcie „Nexus One (WebUI) używa `<nexus-shell>` z Lit”) | witryna, Nexus AI, Nexus Mail, Nexus One (w repozytoriach aplikacji) | 23 | 61,5–101,5 |
| 7. Pole wyszukiwania i powłoka 1.1 | kroki „Pole wyszukiwania powłoki” (rozstrzygnięcia od „Wpisy `status=planned` w przełączniku aplikacji” do „Skrót jednoklawiszowy `/` można wyłączyć preferencją”) i „Podpowiedzi wyszukiwania (powłoka 1.1)” (rozstrzygnięcie „Podpowiedzi wyszukiwania przez BFF gospodarza”) | combobox, skróty, tryb `>`; podpowiedzi przez BFF gospodarza | 4,5 | 90–126 |
| 8. Wygaszenie | krok „Wygaszenie” | 2.0.0 bez warstw zgodności i `.dark`, usunięcie trzech starych systemów | 2 | 74,5–76,5 |
| **Razem `design`** | | | **98** | |

Kroki poza składnikiem `design` (liczone w planach właścicieli):

| Krok | Składnik | Zakres |
|---|---|---|
| `home.18` | `home` | preferencja `single_key_shortcuts` w `shared_preferences` (rozstrzygnięcie „Skrót jednoklawiszowy `/` można wyłączyć preferencją”) |
| `home.15` | `home` | pola `ShellContext` v1 (`user.initials`, `user.picture_url`, pełne `apps[]`, `links.billing`, `links.support`, `unread_count`, `extensions`) w trasie kontekstu |
| `search.14` | `search` | trasa `GET /api/search/v1/internal/accounts/{sub}/suggest` (zakres `nexus.search.internal`) |
| kroki „Nowa karta i panel boczny jako nośnik ekosystemu” i „Centrum powiadomień w przeglądarce” | `one` | `MojoShellDataSource`, handler C++, `GET /api/one/v1/shell/context` w serwisie `nexus-one`, licznik na żywo |
| BFF każdej aplikacji | 10 Free, 9 Premium | trasy z rozdziału „Trasy BFF wymagane w każdej aplikacji z interfejsem” przez pomocnik `nexus-api-contracts` w krokach interfejsu aplikacji (zależność od kroku „@nexus/design-shell”) |

Kolejność: etapy 1–2 od dnia 17 (szablon repozytorium — krok „Szkielet repozytorium” planu `platforma`, rejestr pakietów — krok „Rejestr pakietów” planu `platforma`); powłoka 1.0 i wydanie — krok „Wydanie 1.0.0” — dzień 61,5; kamień „Nexus Home z powłoką” — dzień 99; migracje aplikacji po 1.0.0 równolegle; powłoka 1.1 (krok „Podpowiedzi wyszukiwania (powłoka 1.1)”) po kroku „Osadzenie w powłoce i w Nexus One” planu `search`; wydanie 2.0.0 (krok „Wygaszenie”) po krokach od „Migracja witryny” do „Migracja Nexus One”.

```mermaid
flowchart LR
  P["platforma: rejestr npm, szablon"] --> E1["Etap 1: tokeny, kroje, ikony"]
  E1 --> E2["Etap 2: React, Lit, /auth"]
  E1 --> E3["Etap 3: znaki (akceptacja właściciela)"]
  K["platforma: kontrakty wspólne (problemy.json, shell-context.schema.json)"] --> E4
  E2 --> E4["Etap 4: powłoka 1.0, schemat ShellContext v1, tryb teaser, menu konta"]
  E3 --> E5
  E4 --> E5["Etap 5: wydanie 1.0.0"]
  E5 --> E6["Etap 6: witryna, AI, Mail, One, eksport słownika powłoki"]
  S["search: osadzenie w powłoce i w Nexus One"] --> E7["Etap 7: pole wyszukiwania i powłoka 1.1"]
  E5 --> E7
  E6 --> E8["Etap 8: 2.0.0, wygaszenie"]
```

Wydanie: kontrola jakości (lint, typy, testy, kontrast, axe, zrzuty, `size-limit`, `gitleaks`, `osv-scanner`, kontrola `.npmrc`) — `nexus-wydania przyjmij` publikuje 9 pakietów do Verdaccio `<adres rejestru npm>` — przedsionek składnika (dokumentacja) — kanał `wewnetrzna` — aktualizacja wpisu aplikacji w zamku ekosystemu (`components.lock.json`, `package_constraints.same_major`) — przedsionek ekosystemu — produkcja. Zmiana pola `ShellContext` lub zdarzenia DOM = wersja główna z warstwą zgodności przez jedną wersję główną.

## 10. Wpływ na aplikacje i usługi

| Składnik | Co musi zrobić | Kiedy | Kryterium w jego kontroli jakości |
|---|---|---|---|
| `home` (Nexus Home) | trasa `GET /api/home/v1/shell/context` i wersja wewnętrzna w kształcie v1; `PATCH …/shell/preferences`; `single_key_shortcuts`; SSE licznika do `unreadCount`; ekrany `/zaloguj*` z `@nexus/design-react/auth` na hoście wystawcy; karta `home.dashboard.agent` (`dashboard_card`); strona `{home}/support` (formularz zgłoszenia rozstrzygnięcia „Wsparcie i eksploatacja”) | kroki „Ekran `/zaloguj`”, „Kontekst powłoki i API wewnętrzne powłoki” i „Preferencja `single_key_shortcuts` w `shared_preferences`” planu `home` | test kontraktowy `design.shell`; E2E kroku „Testy E2E Playwright” planu `home` |
| `tozsamosc` (`nexus-identity`) | `redirect_uris` według decyzji adresów; opcje WebAuthn w JSON dla `PasskeyButton`; przyjmowanie tokenu klienta natywnego Nexus Home w trasie kontekstu (rozstrzygnięcie „Klienci natywni”) | po decyzji adresów | test klientów `clients/clients.json` |
| `platnosci` (`nexus-billing`) | `type`, `reason`, `upgrade_url` problemów 402/429 zgodne z tabelą banerów (`docs/architecture/design.md`, rozdział „Teksty banera według `reason`”); akceptacja tekstów `subscription_ended`, `plan_not_business`, `limit-planu` z propozycją planu | przed krokiem „@nexus/design-shell” (kontrakt z kroku „`nexus-platform/contracts/`” planu `platforma`) | migawki banerów |
| `platforma` | Verdaccio `danaco-nexus-npm`; kontrola profilu `node` (`.npmrc`, nazwy wycofane); schemat rejestru aplikacji v1; pomocniki BFF w `nexus-api-contracts`; bloki Caddy według decyzji adresów; `connect-src` z pochodzeniem BFF Agenta generowane w budowie głównej | przed krokiem „Repozytorium `nexus-design/kod` z szablonu”; krok „Schemat rejestru aplikacji” planu `platforma` przed krokiem „@nexus/design-shell” | `nexus-wydania repozytorium sprawdz` |
| `witryna` | tokeny, kroje, znaki z pakietów; `.dark` — `data-theme`; `trasy-zarezerwowane.json` z 20 identyfikatorami (tylko przy ścieżkach); strona `/premium` przyjmująca `z` i `from` | krok „Migracja witryny” | Lighthouse dostępność 100, wydajność ≥ 95 |
| 10 aplikacji Free | `<NexusShell currentApp="<id>">` w korzeniu interfejsu, `<main id="content">`, `lang="pl"`, `theme-boot.js` w `<head>`; 4 trasy BFF (rozdział „Trasy BFF wymagane w każdej aplikacji z interfejsem”); `ExtensionSlot` z `declaration` dla każdego punktu z `extensions/premium.json`; brak własnego paska, przełącznika i kodu motywu; `pa11y` na trasach manifestu | krok interfejsu każdej aplikacji (zależność od kroku „@nexus/design-shell”) | test kontraktowy `design.shell`; `free-no-ai`; axe 0 `serious`/`critical` |
| `mail` | migracja z `@nexus-mail/design-system` (krok „Migracja Nexus Mail”); `MessageList`, `Avatar` do `packages/mail-ui`; BIMI z `@nexus/design-brand` | krok „Migracja Nexus Mail” | E2E 20/20 Nexus Mail |
| `one` | WebUI na `nexus-lit.webui.js` i `nexus_tokens.css`; `MojoShellDataSource`; `GET /api/one/v1/shell/context` w serwisie; GRIT ze słownika powłoki; `amoled` z ustawienia przeglądarki | krok „Migracja Nexus One” oraz kroki „Nowa karta i panel boczny jako nośnik ekosystemu” i „Centrum powiadomień w przeglądarce” planu `one` | `browser_tests` WebUI; `a11y-webui.mjs` |
| `search` | trasa wewnętrzna podpowiedzi zamiast CORS; `@nexus/search-ui` tylko na stronie wyników Search | krok „Osadzenie w powłoce i w Nexus One” | E2E podpowiedzi ≤ 300 ms |
| `calendar`, `contacts`, `chat`, `wallet`, `password`, `photos`, `cloud` | jak „10 aplikacji Free”; Password i Wallet — osobne pochodzenie w każdym wariancie adresów | krok interfejsu | jak wyżej |
| 9 usług Premium | powłoka jak Free; `shell.bar.agent` dostarcza `nexus-agent` (pakiet `@nexus/agent-embed` ładowany po `nexus-agent-open`); działania slotów przez BFF Agenta `{agent}/api/agent/v1/actions` (CORS z poświadczeniami wyłącznie w `nexus-agent`, `docs/architecture/agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”); `AgentStatus`, `BeforeAfterCompare` przejęte z `frontend/src/ui` do usług | po kroku „Wydanie 1.0.0” | E2E działania `agent.mail.summarize` na przedsionku ekosystemu |
| `ai` (dawny `frontend` Nexus AI) | krok „Migracja Nexus AI `frontend`”; paleta `ui/CommandPalette.tsx` zastąpiona trybem `>` (właściwość `commands`); własny pasek `shell/ModuleNav.tsx` usunięty | krok „Migracja Nexus AI `frontend`” | `rg -n "ctrlKey.*\"k\"" frontend/src` = 0 poza powłoką |
| klienci natywni (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) | `nativeFetch` w `@nexus/native`; wyjście tokenów `native` albo `android` według decyzji tego rozstrzygnięcia | po decyzji tego rozstrzygnięcia | E2E powłoki w emulatorze Android 15 |

## 11. Stan ujednolicenia innych plików

Ustalenia tego rozwiązania są naniesione w plikach składników (2026-10-04):

| Sprawa | Wersja obowiązująca | Pliki |
|---|---|---|
| kontekst powłoki | schemat `ShellContext` v1 (rozdział „Schemat `ShellContext` v1 (jedyny)”) w trasie `GET /api/home/v1/shell/context` i wersji wewnętrznej | `docs/architecture/home.md`, `docs/architecture/design.md` |
| adresy w wariancie ścieżek | aplikacje Free i usługi Premium pod `danaco-nexus.pl/<id>/`; `/premium/<id>` należy do witryny | `docs/architecture/overview.md`, rozdział „Adresy”, `docs/architecture/design.md`, rozdział „Adresy aplikacji — decyzja” |
| nazwy wariantów adresów | „poddomeny” i „ścieżki”; `docs/architecture/design.md`, rozdział „Materiał do decyzji właściciela” odwzorowuje swoje oznaczenia A/B/C | `docs/architecture/overview.md`, `docs/architecture/design.md` |
| podpowiedzi wyszukiwania | pole w `@nexus/design-shell`; `GET /api/<id>/v1/shell/suggest` BFF gospodarza (rozstrzygnięcie „Podpowiedzi wyszukiwania przez BFF gospodarza”) | `docs/architecture/search.md`, `docs/architecture/design.md` |
| licznik powiadomień | `unread_count` w kontekście (rozstrzygnięcie „Licznik powiadomień”); trasy `/api/home/v1/notifications/*` | `docs/architecture/one.md`, `docs/adr/0007-notifications.md` |
| numeracja kroków | powłoka = krok „@nexus/design-shell”; znaki = krok „`@nexus/design-brand`”; kroki tego rozwiązania = od „Schemat `ShellContext` v1” do „Menu konta” | plany składników |
| pakiety i deklaracje | `@nexus/design-react`, `@nexus/design-lit`, `@nexus/design-shell`; `extensions/premium.json` (rozstrzygnięcie wiążące „Punkty Premium w aplikacjach Free”) | plany składników |
| oferta Premium | `{home}/premium?from=shell` i `{home}/premium?from=<extension_id>` (rozstrzygnięcie „`links.premium`”) | `docs/architecture/design.md`, `docs/architecture/ecosystem-structure.md`, `docs/architecture/home.md` |
| zgłoszenia wsparcia | przeglądarka — `POST /api/home/v1/support/tickets` (BFF) — moduł `support` w `nexus-platform` (`docs/adr/0015-support-and-operations.md`, decyzja „Zgłoszenie z Nexus Home przechodzi przez BFF”); powłoka korzysta tylko z `links.support` | `docs/adr/0015-support-and-operations.md`, `docs/architecture/home.md` |
| `ExtensionSlot` | trzy tryby (rozstrzygnięcie „ExtensionSlot ma trzy tryby”) | `docs/architecture/design.md`, rozdział „Komponent slotu punktów rozszerzeń” |
| nakład `design` | 98 osd (z krokami od „Schemat `ShellContext` v1” do „Menu konta”); krok „Preferencja `single_key_shortcuts` w `shared_preferences`” w planie `home` | plan wykonawczy `design` (poza repozytorium), plan wykonawczy `overview` (poza repozytorium) |

## 12. Ryzyka

| Ryzyko | Skutek | Środek |
|---|---|---|
| Brak zgody na Verdaccio (nowa usługa, straż pakietów) | brak publikacji pakietów `@nexus/*`, stoją kroki 1 i wszystkie aplikacje | zgoda właściciela (`docs/architecture/overview.md`, rozdział „Sprawy do decyzji właściciela”); do tego czasu pliki `.tgz` z `pnpm add file:` wyłącznie na gałęziach próbnych |
| Decyzja o adresach po dniu 30 (decyzja planu głównego „Adresy aplikacji”) | przedsionek ekosystemu bez hostów, `redirect_uris` niegotowe | kod niezależny od wariantu (prefiks API, `urls.<etap>.json`); decyzja jako sprawa „Adresy aplikacji” właściciela |
| Rekordy DNS (blokada zewnętrzna) | aplikacje nie wystawią się pod poddomenami | rekord wieloznaczny `*.danaco-nexus.pl`, `*.test.danaco-nexus.pl`, `*.przedsionek.danaco-nexus.pl` zakłada właściciel |
| Zmiana wyglądu Mail i One (akcent, promienie o 2 px, odstępy) | regresje wizualne, zaskoczenie klientów | jawna aktualizacja wzorców zrzutów w PR migracji; zrzuty przed/po w opisie PR; dla witryny różnica < 0,5% pikseli |
| Ctrl/Cmd+K przejęty przez powłokę | nawyk użytkowników palety Nexus AI | ten sam skrót otwiera pole, w którym `>` daje polecenia — zachowanie dostępne bez nowego skrótu; komunikat w notatce wydania |
| Opóźnienie licznika powiadomień do 120 s w aplikacjach innych niż Home | plakietka spóźniona względem powiadomienia push | akceptowane; przy potrzebie skrócenia — trasa `GET /api/<id>/v1/shell/badge` jako wersja pomocnicza powłoki, bez zmiany schematu |
| Kroje pobierane osobno na każdej poddomenie | ok. 120 kB przy pierwszym wejściu do każdej aplikacji | podzbiory łacińskie, `font-display: swap`, długi `Cache-Control` z sumą w nazwie pliku |
| BFF Agenta bez CORS dla pochodzeń aplikacji z rejestru | działania slotów kończą się błędem sieci | lista pochodzeń z `registry/apps.json` (`docs/architecture/agent-nexus.md`, rozdział „Pakiety klienckie `clients/js`”); scenariusz E2E na przedsionku ekosystemu |
| Akceptacja znaków | krok „`@nexus/design-brand`” nie zamknie się | plansze kierunków w pierwszych 2 osobodniach kroku „`@nexus/design-brand`” |
| Budowa Chromium bez npm | Nexus One nie pobierze pakietów w budowie GN | skrypt `pobierz-nexus-design.sh` z katalogu wersji rejestru składników i kontrolą SHA-256 |

## 13. Sprawy do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja | Termin | Decyzja planu głównego |
|---|---|---|---|---|---|
| 1 | Adresy aplikacji | poddomeny `<id>.danaco-nexus.pl`; ścieżki `danaco-nexus.pl/<id>/` (z Password i Wallet na poddomenach); wspólny host `app.danaco-nexus.pl/<id>` | poddomeny | najpóźniej dzień 30 | decyzja planu głównego „Adresy aplikacji” |
| 2 | Kierunek wariantów znaków | jeden gradient, różne glify; kafel neutralny; gradient rodziny barw + glif | gradient rodziny barw + glif | krok „`@nexus/design-brand`” | decyzja planu głównego „Znaki marki aplikacji” |
| 3 | Znaczenie punktu w znaku | „Twoja AI” (dziś w `LOGO_CONCEPTS.md`); „Ty — środek środowiska” | „Ty”; AI wyraża znak Agenta Nexus (zgodnie z zasadą „Nexus nie jest AI”) | krok „`@nexus/design-brand`” | decyzja planu głównego „Znaki marki aplikacji” |
| 4 | Wycofanie motywu `midnight` | zachować; wycofać | wycofać | krok „`@nexus/design-tokens`” | decyzja planu głównego „Potwierdzenie rozstrzygnięć planu głównego i rejestrów decyzji plików składników” |
| 5 | Instalacja Verdaccio (`danaco-nexus-npm`) | zgoda; inny rejestr npm | zgoda | przed krokiem „Repozytorium `nexus-design/kod` z szablonu” (dzień 17) | decyzja planu głównego „Instalacja Verdaccio i indeksu PEP 503 (straż pakietów)” |
| 6 | Skrót Ctrl/Cmd+K dla wyszukiwania w całym ekosystemie (paleta poleceń jako tryb `>`) | jak w rozstrzygnięciu „Skróty Ctrl/Cmd+K i `/` należą do powłoki”; osobny skrót palety | jak w rozstrzygnięciu „Skróty Ctrl/Cmd+K i `/` należą do powłoki” | krok „Pole wyszukiwania powłoki” | decyzja planu głównego „Potwierdzenie rozstrzygnięć planu głównego i rejestrów decyzji plików składników” |
| 7 | Rekordy DNS poddomen i `*.przedsionek` | — | rekordy wieloznaczne | najpóźniej dzień 30 | decyzja planu głównego „DNS i certyfikaty” |

---

*Nexus 2.0 — rozwiązanie „System projektowy i nawigacja między aplikacjami”, na podstawie stanu kodu z 2026-10-04.*

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
