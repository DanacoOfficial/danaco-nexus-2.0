<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           docs/architecture/design.md -->
<!-- Responsibility:   Documents design.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# Architektura — system projektowy i powłoka (`design`, repozytorium `nexus-design`)

> Nexus 2.0 startuje bez migracji danych z Nexusa 1.0 (decyzja właściciela 07.10.2026; `docs/adr/0010-start-without-data-migration.md`): klienci zakładają konta w 2.0 na pustych danych. Opisy trzech okien przełączenia migracji (tożsamość, płatności i profil Home; poczta, kalendarze i MX `nexus.mail.pl`; chmura, AI, strony i witryna), kroków `migracja.NN`, skryptów i tras importu oraz wartości `method=migration` w tym dokumencie są materiałem informacyjnym, nie wchodzą do planu budowy i nie są zależnością żadnego kroku.

| Pole | Wartość |
|---|---|
| Dokument | `docs/architecture/design.md` (para: plan wykonawczy `design` (poza repozytorium)) |
| Składnik | `design` — system projektowy (tokeny, kroje, ikony, komponenty React i Lit), powłoka nawigacji między aplikacjami, znaki marki; rozstrzygnięcie „System projektowy i nawigacja między aplikacjami” |
| Repozytorium | `nexus-design/kod` (pakiety `@nexus/design-*` publikowane do Verdaccio <adres rejestru npm>; dokumentacja jako witryna statyczna) |
| Pozycja w tabeli składników | `n = 4` (rozdział „Identyfikatory składników” w `docs/architecture/overview.md`); wartości — rozdział „Kontrakty wspólne, wartości składnika i oznaczenia” |
| Warstwa | fundament (warstwa 1): Nexus Home, tożsamość, platforma, płatności, system projektowy, witryna, migracja |
| Data | 2026-10-04 |

## 0. Kontrakty wspólne, wartości składnika i oznaczenia

Plik stosuje rozstrzygnięcia wiążące i kontrakty wspólne z `docs/architecture/overview.md` (rozdział „Rozstrzygnięcia wiążące (2026-10-04)” i załącznik „Kontrakty wspólne — treść pełna”): punkty rozszerzeń Premium (załącznik „Punkty rozszerzeń Premium”, rozstrzygnięcie „Punkty Premium w aplikacjach Free”), rejestr aplikacji (załącznik „Rejestr aplikacji”), wersje narzędzi (załącznik „Wersje narzędzi”) i rejestr pakietów (załącznik „Rejestr pakietów”). Tabela podaje wartości tego składnika.

| Element | Wartość dla `design` |
|---|---|
| Identyfikator kodu, pozycja `n` | `design`, 4 |
| Repozytorium | `nexus-design/kod`, rodzaj `package` w potoku (kontrakt `design.shell`) |
| Porty | blok 9240–9249 zarezerwowany, nieużywany (składnik bez usługi) |
| Konta, bazy, Valkey | brak (bez danych osobowych i bez procesu serwerowego) |
| Pakiety | 9 pakietów npm `@nexus/design-*` (rozdział „Wykaz nazw pakietów npm”) w Verdaccio `<adres rejestru npm>`; rastry znaków i pliki Chromium w katalogu wersji rejestru |
| Hosty | dokumentacja komponentów wyłącznie w przedsionku składnika `https://design.przedsionek.danaco-nexus.pl/` (`noindex`) |
| Tokeny i zdarzenia | brak (powłoka rozmawia wyłącznie z BFF aplikacji gospodarza; składnik nie publikuje zdarzeń) |

Numeracja rozdziałów jest wspólna dla pary plików: rozdziały „Rola, zakres Free/Premium i ochrona danych”, „Architektura” oraz od „Rozwiązanie — system projektowy i nawigacja między aplikacjami” do „Styki” są w tym pliku, rozdział „Plan wykonawczy” — w plan wykonawczy `design` (poza repozytorium). Kroki planu mają identyfikatory `design.01` … `design.23`; kroki innych planów zapisuje się `<składnik>.<numer>` (`docs/architecture/overview.md` rozdz. 0.5). Pełny schemat kontekstu powłoki `ShellContext` v1 i rozstrzygnięcia od „Jeden schemat ShellContext v1” do „Menu konta” dotyczące powłoki ustala `docs/adr/0008-design-system-and-navigation.md` (rozdziały „Architektura pakietów i tokenów” i „Powłoka Nexus Home — kontrakt”); ten plik je stosuje.

## 1. Rola, zakres Free/Premium i ochrona danych

### 1.1 Rola

`nexus-design` dostarcza wszystkim aplikacjom ekosystemu jeden wygląd i jedną powłokę: tokeny (`@nexus/design-tokens`), integrację Tailwind (`-tailwind`), kroje (`-fonts`), ikony (`-icons`, w tym `icons/app/<id>.svg` dla rejestru aplikacji), style (`-styles`), komponenty Lit (`-lit`) i React (`@nexus/design-react`, w tym `/auth` dla ekranów logowania), znaki (`-brand`) i powłokę `@nexus/design-shell` (`/core`, `/theme`, `/react`, `/element`, `/theme-boot.js`) z przełącznikiem aplikacji, paskiem konta i elementem `shell.bar.agent`. Kontekst powłoki aplikacja pobiera z `GET /api/<id>/v1/shell/context` (dane z Nexus Home), preferencje zapisuje `PATCH /api/<id>/v1/shell/preferences`.

### 1.2 Zakres Free i Premium

| Obszar | Free | Premium |
|---|---|---|
| Komponenty, tokeny, powłoka | wszystkie aplikacje Free | usługi Premium — te same pakiety |
| `shell.bar.agent` (element powłoki, nie punkt rozszerzenia) | brak węzła w DOM | otwiera Agenta Nexus w panelu bocznym |
| Baner „brak usługi Premium” | komponent dla odpowiedzi 402 `wymagany-premium` (kontrakt z części uprawnień `platnosci`) | — |

### 1.3 Bezpieczeństwo i RODO w skrócie

Składnik nie przechowuje danych osobowych (pakiety i dokumentacja statyczna); nie jest odbiorcą `identity.account.deleted` ani eksportu. Powłoka zapisuje preferencje wyłącznie przez trasę aplikacji do Nexus Home i w `localStorage` pod kluczem `nexus:preferences` (bez danych identyfikujących). Dostępność WCAG 2.2 AA jest testem kontroli jakości (rozdział „Dostępność WCAG 2.2 AA — kryteria jako testy kontroli jakości”).

Co składnik przejmuje z trzech obecnych systemów wyglądu (Nexus AI, Nexus Mail, witryna) — rozdziały „Inwentarz trzech obecnych systemów (i kopii w witrynie)” i „Przechodzi / wydzielić / zbudować / wygasić”.

## 2. Architektura

### 2.1 Cel i miejsce w ekosystemie

`nexus-design` jest jedynym źródłem wartości wizualnych, komponentów, znaków i powłoki nawigacji całego ekosystemu: Nexus Home, 10 aplikacji Free, 9 usług Premium, witryny `danaco-nexus.pl` i WebUI przeglądarki Nexus One. Dostarcza wyłącznie biblioteki i zasoby czasu budowy (pakiety npm, pliki SVG/PNG/ICO, nagłówek C++); nie ma własnej usługi uruchomieniowej. Jedynym artefaktem uruchomieniowym jest statyczna dokumentacja komponentów. W potoku opisanym w `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, składnik ma rodzaj `package` i udostępnia kontrakt `design.shell` (wersja pakietu powłoki w `components.lock.json`).

Zasada nadrzędna przeniesiona z `design-tokens/README.md` Nexus AI: wartość wizualna istnieje wyłącznie jako token w pliku JSON (W3C DTCG); CSS, TypeScript, nagłówek Chromium i każda inna postać są wynikiem generatora.

### 2.2 Inwentarz trzech obecnych systemów (i kopii w witrynie)

#### 2.2.1 Położenie, format i sposób budowy

| Cecha | Nexus AI | Nexus One | Nexus Mail | Witryna `danaco-nexus-pl` |
|---|---|---|---|---|
| Ścieżka źródeł | `nexus-ai/design-tokens/*.json` (9 plików: `colors`, `typography`, `spacing`, `radius`, `shadows`, `animation`, `effects`, `layout`, `icons`); `marka/design-tokens` to dowiązanie do tego katalogu | `nexus-one-1/nexus-design-system/packages/tokens/src/core/*.json` (5) + `src/themes/{light,dark,amoled,midnight}.json` | `nexus-mail/nexus-mail/packages/design-system/tokens/primitives.tokens.json` + `tokens/themes/*.tokens.json` (4) | brak źródeł — `src/style/tokens.css` to kopia `nexus-ai/design-tokens/dist/tokens.css` (identyczna treść, suma w `narzedzia/zasoby.sha256`, kopiuje `narzedzia/zasoby.sh`) |
| Format | W3C DTCG z rozszerzeniem `$extensions.pl.danaco.oklch`; wymiary jako napisy (`"14px"`) | W3C DTCG 2025 (wymiary jako obiekty `{value, unit}`, cienie jako obiekty) | W3C DTCG 2025 (jak Nexus One), aliasy `{color.violet.600}` | — |
| Budowa | `python3 design-tokens/build.py` — `dist/tokens.css`; kopia do `frontend/src/tokens.css` przez `frontend/scripts/zasoby.py` | `node scripts/build.ts` (Style Dictionary 5) — `dist/css/tokens.css`, `dist/ts/tokens.js`, `dist/chromium/nexus_theme_tokens.h` i `nexus_tokens.css` | `scripts/build-tokens.mjs` (Style Dictionary 5) — `dist/css/tokens.css`, `dist/ts/tokens.js`, `dist/native/tokens.js` (React Native, liczby) | `narzedzia/zasoby.sh` (kopiowanie, kontrola SHA-256) |
| Przedrostek zmiennych CSS | brak (`--space-4`, `--fg`, `--accent`) | `--nx-` | `--nm-` | brak (jak Nexus AI) |
| Liczba zmiennych CSS | 339 | 295 | 396 | 339 |
| Przełączanie motywu | klasa `.dark` na `<html>` (`frontend/src/theme.ts`), domyślnie ciemny; kolor `theme-color` `#0D0F17`/`#F9FAFE` | atrybut `data-theme` + `prefers-color-scheme` bez atrybutu; domyślnie jasny | atrybut `data-theme`; jasny także na `:root` | klasa `.dark` (`witryna.css`: `:root:not(.dark)`) |
| Motywy | jasny, ciemny | light, dark, amoled, midnight | light, dark, amoled, midnight | jasny, ciemny |
| Ograniczenie ruchu | w komponentach (`ui/useReducedMotion.ts`) | `@media (prefers-reduced-motion)` w tokenach | `prefers-reduced-motion` zeruje czasy w tokenach | arkusze witryny |
| Test kontrastu | brak testu maszynowego tokenów (zasady w `marka/design-system/DESIGN_SYSTEM.md`) | `packages/tokens/src/contrast-pairs.ts` + `test/contrast.test.ts`, WCAG 2.2 AA we wszystkich motywach | `src/themes.ts` + `src/themes.test.ts`: tekst 4,5:1, obramowania, fokus i wypełnienie akcentu 3:1 | Lighthouse 100/100  |
| Komponenty | React 19: 28 w `frontend/src/ui` (Button, Badge, Card, Checkbox, CommandPalette, Dialog, EmptyState, Field, Input, Kbd, Menu, Progress, Select, Sheet, Skeleton, Switch, Table, Tabs, Textarea, Toast, Tooltip, AgentStatus, BeforeAfterCompare, GranicaBledu, ObszarOgloszen, PageTransition, Stagger, Icons) + powłoka `frontend/src/shell` (ModuleNav, Paleta, Toasts, PasekKontaProbnego, BezPolaczenia) | Lit 3: 16 elementów `nx-*` (`nx-avatar`, `nx-badge`, `nx-button`, `nx-card`, `nx-checkbox`, `nx-dialog`, `nx-empty-state`, `nx-menu`, `nx-menu-item`, `nx-progress`, `nx-side-panel`, `nx-spinner`, `nx-switch`, `nx-tabs`, `nx-text-field`, `nx-toast-region`); React: te same 15 (`packages/react/src/index.ts`); wspólny CSS `packages/styles/src` (13 plików) | `src/web`: Avatar, MessageList (wirtualizowana, `@tanstack/react-virtual`) — komponenty dziedzinowe poczty | komponenty Astro (`Nawigacja`, `Stopka`, `LukHero`, …) |
| Dokumentacja | `marka/design-system/DESIGN_SYSTEM.md`, `marka/ui-kit/COMPONENT_LIBRARY.md`, `marka/motion/MOTION_GUIDELINES.md`, plansze PNG, brand book PDF | Storybook (`apps/storybook`), galeria (`apps/gallery`), `docs/design-system/*.md` | Storybook 10 (`storybook-static/`), port 13106 | — |
| Testy regresji wizualnej i dostępności | `@axe-core` w `frontend/package.json` (`scripts/kopiuj-axe.mjs`) | `apps/gallery/tests/visual.spec.ts`: zrzuty Playwright + `AxeBuilder` (brak naruszeń serious/critical) | brak regresji wizualnej | Lighthouse |
| Publikacja | brak (kopia plików) | brak — pakiety `@nexus/*` (`@nexus/tokens`, `@nexus/styles`, `@nexus/lit`, `@nexus/react`, `@nexus/brand`) tylko w obszarze roboczym pnpm; CI `nexus-one-1/.github/workflows/nexus-design-system.yml` buduje, testuje, robi zrzuty, nie publikuje | brak — `@nexus-mail/design-system` ma `"private": true` | — |
| Użycie w aplikacjach | `frontend` (74 pliki, 1865 odwołań `var(--…)`), Tailwind 4 przez `@theme inline` w `styles.css` | `nexus-account/portal` (React); WebUI przeglądarki **nie importuje** `@nexus/lit` — `resources/sidebar/sidebar_app.css.ts` i pozostałe mają wartości przepisane ręcznie (`--canvas: #f7f7fb` …) na Lit z Chromium (`//resources/lit/v3_0/lit.rollup.js`); kod C++ `nexus_color_mixer.cc` włącza `nexus_theme_tokens.h` | `apps/web` (Next.js 16, Tailwind 4: `globals.css` importuje `tokens.css` i `web.css`), `account-center`, `admin`, `mobile` (Expo/React Native — `native`); 54 odwołania `--nm-` w 3 plikach, reszta przez klasy Tailwinda | 9 plików z `var(--…)` |

#### 2.2.2 Znaki i marka

| Cecha | Nexus AI (znak macierzysty) | Nexus One | Nexus Mail |
|---|---|---|---|
| Źródło | `marka/logo/` (`svg/` 28 plików: symbol, monogram, logo poziome i pionowe z hasłem i bez, mono, wordmark; `png/`, `pwa/`, `splash/`), `LOGO_CONCEPTS.md` | `packages/brand` (`src/logo-geometry.ts`, generatory `scripts/generate-*.ts`, `@resvg/resvg-js`), ADR-0046 „Laguna” | `packages/brand` (`scripts/build-logos.py`, `build-assets.py`, `rsvg-convert`), ADR-0013 |
| Kafel | superelipsa n = 4,6 | ta sama | ta sama (ścieżki kopiowane ze źródła) |
| Gradient | Aurora 135°: `#FF8A5B` — `#F2528F` — `#7B5CFF` — `#3BA7FF` | Laguna 135°: `#16DDAB` — `#12A4C9` — `#1761FF` — `#5932FF` | Aurora |
| Glif | łuk „n” (oś R 19, grubość 12 j.) + punkt r 6,5 w środku okręgu łuku | pierścień „o” (R 19, grubość 12) + punkt-satelita pod 45° | dwa łuki w „m”, **bez punktu** |
| Napis | Figtree, „danaco” drugorzędne + „nexus” | „nexus” Bold 700 + „one” Medium 500 | „nexus” + „mail” Figtree 500, drugorzędny `#787B87` / `#9A9EA9` |
| Zasoby | PWA, splash, favicon | ICO, ICNS, ikona macOS, rastry, sklepy | favicon, PWA, ICO/ICNS, Android adaptive, iOS, splash, BIMI (SVG Tiny PS) |
| Kroje | `frontend/public/kroje/inter.woff2`, `figtree.woff2`; witryna dodatkowo `cascadia.woff2` | `packages/brand/fonts/InterVariable.ttf`, `Figtree-Bold/Medium.ttf` (OFL); WebUI `figtree_bold.woff2`, `figtree_medium.woff2` | Figtree jako krój podstawowy (tokeny) |

Wniosek: rodzina znaku już istnieje i jest spójna konstrukcyjnie (kafel n = 4,6, grubość 12 j., zakończenia półkoliste); różnią się glif i gradient. To jest gotowa reguła dla wariantów na 10 aplikacji (rozdział „Znaki: warianty na Nexus Home, 10 aplikacji i Nexus Premium”).

#### 2.2.3 Konflikty wartości tokenów i rozstrzygnięcia

Zasada rozstrzygania: wygrywa wartość, która jest dziś na produkcji publicznej (Nexus AI i witryna — ten sam plik tokenów) i ma udokumentowane uzasadnienie w księdze marki; od Nexus One i Nexus Mail przejmujemy mechanizmy (DTCG 2025, Style Dictionary, `data-theme`, testy kontrastu, wyjście Chromium), których Nexus AI nie ma.

| Obszar | Nexus AI | Nexus One | Nexus Mail | Rozstrzygnięcie w `nexus-design` |
|---|---|---|---|---|
| Przedrostek zmiennych | brak | `--nx-` | `--nm-` | `--nx-` dla wszystkich; warstwy zgodności `compat/nexus-ai.css` i `compat/nexus-mail.css` (aliasy starych nazw) na czas migracji, usuwane w wersji 2.0.0 |
| Format źródła | DTCG, wymiary jako napis | DTCG 2025 | DTCG 2025 | DTCG 2025 (wymiary `{value, unit}`); OKLCH zachowany w `$extensions.pl.danaco.oklch` |
| Generator | `build.py` (Python) | Style Dictionary 5 | Style Dictionary 5 | Style Dictionary 5 (`usesDtcg`); `build.py` wygaszony |
| Akcent (skala główna) | `primary` hue 287: 400 `#A298FE`, 500 `#8A72FE`, 600 `#754DF7`, 700 `#5F3ACD`, 800 `#4928A5` | `iris`: 400 `#9a8fff`, 500 `#7465f5`, 600 `#4f3fe0`, 700 `#4232c4`, 800 `#3627a6` | `violet`: 400 `#9377FF`, 500 `#7B5CFF`, 600 `#6A45F5`, 700 `#5733D6` | skala `primary` Nexus AI bez zmian (11 stopni, OKLCH); `iris` i `violet` wygaszone |
| Tekst akcentu (jasny / ciemny) | `primary-700` / `primary-400` | `#4232c4` / `#b5acff` | `violet-600` / `violet-300` | `primary-700` / `primary-400`; test kontrastu 4,5:1 obowiązkowy |
| Neutralne | `neutral` hue 272: 50 `#F9FAFE` … 950 `#0D0F17`, 11 stopni | ciepło-fioletowe `#f7f7fb` … `#16151f`, 9 stopni | 16 stopni: 25 `#F9FAFE`, 50 `#F2F3F8`, 100 `#E7E9F0`, 550 `#666975`, 600 `#5C5F6B`, 850 `#1F212B`, 950 `#0D0F17` | skala Nexus AI; stopnie Mail 25/550/850 mapowane w warstwie zgodności na 50/600/900 (różnica ΔE < 3, sprawdzana testem) |
| Barwy stanów (600) | błąd `#D02A56`, sukces `#028C57`, ostrzeżenie `#A16804`, informacja `#017ACA` | `#c0262d`, `#1b7a3e`, `#8a5a00`, `#1f5fbf` (fg) | czerwony 700 `#B3261E`, zielony 700 `#1B6E3E`, bursztyn 700 `#8A4F00` | skale Nexus AI (`error`, `success`, `warning`, `info` 50–950) i role `--nx-danger`, `--nx-success`, `--nx-warning`, `--nx-info` z wariantami `-soft`, `-fill` |
| Gradient marki | Aurora | Laguna | Aurora | Aurora = znak Nexus, Nexus Home i Nexus Premium; gradienty rodzin barw aplikacji (rozdział „Znaki: warianty na Nexus Home, 10 aplikacji i Nexus Premium”) wyłącznie w kaflach znaków, nigdy pod tekstem |
| Motywy | jasny, ciemny | light, dark, amoled, midnight | light, dark, amoled, midnight | tokeny: `light`, `dark`, `amoled`; `midnight` wygaszony (zmniejsza macierz testów o 25%; brak go w Nexus AI i witrynie). Preferencja konta `theme` ∈ {`system`, `light`, `dark`} — wartości z `docs/architecture/home.md` (`shared_preferences.theme`) i `docs/architecture/overview.md` (`home.preferences.changed`). `amoled` nie jest preferencją konta: to wariant urządzenia, który ustawiają wyłącznie WebUI Nexus One i klienci natywni (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”), gdy preferencja daje ciemny wygląd, a lokalne ustawienie urządzenia „ekran OLED” jest włączone |
| Motyw domyślny | ciemny | jasny (system) | jasny | `system` (`prefers-color-scheme`); wybór użytkownika w preferencji `theme` konta Nexus Home |
| Mechanizm motywu | klasa `.dark` | `data-theme` | `data-theme` | `data-theme` na `<html>`; selektor `.dark` utrzymany w `compat/nexus-ai.css` do 2.0.0 |
| Krój interfejsu | Inter | Inter Variable | Figtree | Inter Variable (interfejs i tekst) |
| Krój nagłówków | Figtree | Inter | Figtree | Figtree (nagłówki, napisy znaków) |
| Krój kodu | Cascadia Code, JetBrains Mono | JetBrains Mono, Cascadia Code | Cascadia Code | Cascadia Code, potem JetBrains Mono |
| Stopnie pisma | 2xs 11, xs 12, sm 13, md 14, base 15, lg 18, xl 22, 2xl 28, 3xl 35, 4xl 44, 5xl 55, 6xl 69 (skala 1,25) | 12, 13, 14, 16, 18, 22, 28, 40 | 12, 13, 14, 16, 20, 24, 32 | skala Nexus AI; publiczne API to role `text-style-*` (body, body-sm, body-lg, caption, label, title, h1–h4, display, overline, code); 11 px dozwolone tylko dla `overline` (wersaliki) |
| Interlinia | 1,1 / 1,25 / 1,5 / 1,65 | 1,2 / 1,45 / 1,6 | — | Nexus AI |
| Odstępy | klucz × 4 px (`space-1` = 4, `space-3` = 12), `0-5` = 2 | klucz porządkowy (`space-1` = 2, `space-3` = 8, `space-4` = 12) | klucz × 4 px | klucz × 4 px (Nexus AI i Mail); Nexus One przechodzi przez codemod mapujący 1 — 0-5, 2 — 1, 3 — 2, 4 — 3, 5 — 4, 6 — 5, 7 — 6, 8 — 8, 9 — 10, 10 — 12, 11 — 16; role `space-role-*` z Nexus AI |
| Promienie | xs 4, sm 6, md 10, lg 14, xl 20, 2xl 28, pill, `icon` 22,5% | sm 4, md 8, lg 12, xl 16, pill | sm 4, md 8, lg 12, xl 20, full | Nexus AI (księga marki, produkcja); dla Mail i One wizualna zmiana o 2 px na `md`/`lg`, aktualizacja wzorców zrzutów w kroku migracji |
| Cienie | soft, medium, floating, hard, glass, glow-ai (osobno dla jasnego i ciemnego) | `shadow.1–4` + elewacja flat/raised/floating/modal | brak | nazwy elewacji z Nexus One (`--nx-elevation-flat|raised|floating|modal`) z wartościami Nexus AI (flat = soft, raised = medium, floating i modal = floating; modal dodatkowo `scrim`); `hard` i `glass` jako efekty; `glow-ai` przemianowany na `--nx-effect-glow-premium` i dozwolony tylko w elementach Premium (Free bez AI) |
| Czasy ruchu | instant 80, fast 140, base 200, moderate 280, slow 420, slower 640, ambient 2400 | instant 0, fast 120, moderate 200, slow 280, page 360 | instant 80, fast 150, normal 240, slow 360 | Nexus AI (ta sama nazwa `moderate` znaczy dziś 280 i 200 — rozstrzyga produkcja); `prefers-reduced-motion: reduce` oraz preferencja konta `reduced_motion` (`home`) zerują czasy w tokenach (wzorzec Mail) |
| Krzywe | standard (0.2,0,0,1), enter (0,0,0,1), exit (0.3,0,1,1), emphasized (0.2,0,0,1.25) | emphasized (0.3,0,0,1.15) | emphasized (0.05,0.7,0.1,1) | standard/enter/exit zgodne we wszystkich trzech; `emphasized` z Nexus AI |
| Warstwy (z-index) | brak | base 0 … tooltip 700 | brak | skala Nexus One + `shell` 250 (powłoka nad paskiem bocznym, pod menu) |
| Punkty przełamania | sm 640, md 768, lg 1024, xl 1280, 2xl 1536 | brak | brak | Nexus AI |
| Ikony | `icons.json`: siatka 24, obrys 2 j., `currentColor`; `ui/Icons.tsx` 18 ikon | ikony w komponentach Lit | brak | Nexus AI jako norma; pakiet `@nexus/design-icons` |

### 2.3 Repozytorium i moduły

Repozytorium `nexus-design/kod`; profil kontroli jakości `node` (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Wspólna kontrola jakości”). Wersje narzędzi wyłącznie z `nexus-platform/wersje-narzedzi.toml` (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”): **Node 26** (na serwerze 26.8.2), **pnpm 12** (na serwerze 12.4.2, magazyn `<magazyn pakietów pnpm>`), TypeScript 6 (jak `nexus-one-1/nexus-design-system/package.json`). Plik `.nvmrc` = wersja z `wersje-narzedzi.toml`; kontrola jakości „Wersja interpretera i narzędzi” (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”) odrzuca różnicę. Pole `engines.node` w każdym pakiecie: `>=26`.

Wszystkie pakiety mają zakres npm **`@nexus`** i przedrostek nazwy `design-` — ten sam zakres co `@nexus/identity-client` (`docs/architecture/identity.md`, krok „Pakiety klienckie nexus-identity-client”) i `@nexus/entitlements` (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”). Przedrostek `design-` usuwa kolizję z niepublikowanymi pakietami obszaru roboczego Nexus One (`@nexus/tokens`, `@nexus/react`, `@nexus/lit`, `@nexus/styles`, `@nexus/brand`) w czasie migracji. Miejsce publikacji: rejestr npm produkcji wewnętrznej (rozdział „Rejestr pakietów npm”). Dokument używa wyłącznie pełnych nazw z wykazu w rozdziale „Wykaz nazw pakietów npm”; skróty bez zakresu nie występują.

| Pakiet (katalog) | Zawartość | Wyjście | Publikacja |
|---|---|---|---|
| `@nexus/design-tokens` (`packages/tokens`) | źródła DTCG: `tokens/base/*.json` (kolor, typografia, odstępy, promienie, cienie, ruch, warstwy, układ, ikony), `tokens/themes/{light,dark,amoled}.json`, `tokens/brand/*.json` (Aurora, gradienty rodzin barw); `src/contrast-pairs.ts`; generator Style Dictionary | `dist/css/tokens.css` (`--nx-*`, `:root` + `[data-theme]` + `prefers-color-scheme` + `prefers-reduced-motion` + `[data-reduced-motion]`), `dist/css/themes/*.css`, `dist/css/compat/nexus-ai.css`, `dist/css/compat/nexus-mail.css`, `dist/js/tokens.js` + `.d.ts` (ESM), `dist/json/tokens.resolved.json`, `dist/chromium/nexus_theme_tokens.h` + `nexus_tokens.css`; warunkowo (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”): `dist/native/tokens.js` (React Native) albo `dist/android/NexusTokens.kt` (Compose) | rejestr npm produkcji wewnętrznej; pliki Chromium dodatkowo w katalogu wersji rejestru `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna” |
| `@nexus/design-tailwind` (`packages/tailwind`) | preset Tailwind CSS 4 (konfiguracja w CSS) | `theme.css`: `@import "@nexus/design-tokens/css/tokens.css"`, `@theme inline { … }` mapujące `--color-*`, `--spacing-*`, `--radius-*`, `--font-*`, `--shadow-*`, `--ease-*` na `--nx-*`; `@custom-variant dark ([data-theme=dark] &, [data-theme=amoled] &)` | rejestr npm |
| `@nexus/design-fonts` (`packages/fonts`) | Inter Variable, Figtree 500/700, Cascadia Code; podzbiory łaciński + łaciński rozszerzony A (polskie znaki) | `woff2/*.woff2`, `fonts.css` (`@font-face`, `font-display: swap`), licencje OFL | rejestr npm |
| `@nexus/design-icons` (`packages/icons`) | ikony interfejsu: siatka 24, obrys 2 j., `currentColor`; źródła SVG, generator | `svg/*.svg`, `sprite.svg`, `react/index.js` (komponenty `Icon<Nazwa>`), `lit/index.js` (`nx-icon name="…"`), `icons.json` (wykaz z opisami) | rejestr npm |
| `@nexus/design-styles` (`packages/styles`) | CSS komponentów niezależny od biblioteki (z `nexus-design-system/packages/styles`) | `dist/*.css` + `dist/index.js` (`CSSStyleSheet` do `adoptedStyleSheets` w Lit) | rejestr npm |
| `@nexus/design-react` (`packages/react`) | komponenty React 19 (rozdział „Komponenty (wspólne API React i Lit)”), w tym podścieżka `auth` z komponentami ekranów logowania i MFA (rozdział „Komponenty ekranów logowania i MFA”) | ESM + `.d.ts`, `styles.css`; podścieżki `@nexus/design-react`, `@nexus/design-react/auth` | rejestr npm |
| `@nexus/design-lit` (`packages/lit`) | elementy `nx-*` (Lit 3), te same nazwy i stany co React | `dist/index.js` (ESM, `lit` jako zależność), `dist/webui/nexus-lit.webui.js` (jeden plik z `lit` jako importem zewnętrznym `//resources/lit/v3_0/lit.rollup.js` dla WebUI Chromium) | rejestr npm; plik `webui` dodatkowo w katalogu wersji rejestru `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna” (`pliki/webui/`) z sumą SHA-256 |
| `@nexus/design-shell` (`packages/shell`) | powłoka nawigacji: `core` (źródło danych z BFF, pamięć podręczna, obsługa problemów RFC 9457, stan), `theme` (jedyna implementacja stosowania motywu — rozdział „Model danych”), `react` (`<NexusShell>`, banery planu, `ExtensionSlot`, `ExtensionResultPanel`), `element` (`<nexus-shell>` i odpowiedniki `nx-*` w Lit) | podścieżki `@nexus/design-shell/core`, `/theme`, `/react`, `/element`, `/theme-boot.js` (skrypt motywu przed pierwszym malowaniem, plik zewnętrzny zgodny z `script-src 'self'`) | rejestr npm; wersja w `components.lock.json` jako kontrakt `design.shell` (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”) |
| `@nexus/design-brand` (`packages/brand`) | znaki: Nexus, Nexus Home, Nexus Premium, 10 aplikacji, 9 usług Premium; geometria liczona w `src/geometry/*.ts` (z `nexus-design-system/packages/brand/src/logo-geometry.ts`), generator rastrów (`@resvg/resvg-js`) | `assets/<id>/`: `symbol.svg`, `symbol-16.svg`, `symbol-mono.svg`, `lockup-light.svg`, `lockup-dark.svg`, `favicon.svg`, `favicon.ico`, `pwa/*.png` (192, 512, maskable), `android/` (adaptive: tło, pierwszy plan, monochrom), `ios/AppIcon.appiconset`, `macos/*.icns`, `windows/*.ico`, `store/*.png`; Mail dodatkowo `bimi.svg`; `icons/app/<id>.svg` (ikona przełącznika; identyfikator w rejestrze `app-<id>` — `docs/architecture/overview.md`, załącznik „Rejestr aplikacji”); `manifest.json` (wykaz zasobów z sumami) | rejestr npm (SVG, `icons/app`, manifest); rastry (ok. 40 MB) wyłącznie w katalogu wersji rejestru `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna” (`pliki/brand/`), poza npm |
| `apps/docs` | Storybook 10 (React + Web Components), strony zasad (z `marka/design-system/DESIGN_SYSTEM.md`, `MOTION_GUIDELINES.md`, `LOGO_CONCEPTS.md`), wzorce użycia powłoki | statyczny katalog HTML | artefakt wersjonowany do produkcji wewnętrznej (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”); wystawiony w przedsionku repozytorium pod `https://design.przedsionek.danaco-nexus.pl/` (host według konwencji środowisk `docs/architecture/overview.md`: `<id>.przedsionek.danaco-nexus.pl`) z `X-Robots-Tag: noindex`; bez wystawienia publicznego |
| `apps/gallery` | strony testowe: każdy komponent w każdym stanie i motywie, osobno React i Lit; powłoka w stanach z rozdziału „Zachowanie offline i przy błędzie”; atrapa BFF `GET /api/<id>/v1/shell/context`, `PATCH /api/<id>/v1/shell/preferences`, `POST /api/<id>/v1/auth/logout` (Playwright `route`, odpowiedzi walidowane schematem `shell-context.schema.json` z kroku „Schemat rejestru aplikacji”, problemy z `problemy.json` z kroku „nexus-platform/contracts/”) | — | tylko CI |
| `tools/codemods` | `nexus-ai-vars` (stare nazwy — `--nx-*`), `nexus-one-space` (przenumerowanie odstępów), `nexus-mail-vars` (`--nm-*` — `--nx-*`), `theme-class` (`.dark` — `[data-theme]`) | skrypty jscodeshift/postcss | w repozytorium, uruchamiane w krokach migracji od „Migracja witryny” do „Migracja Nexus One” |

#### 2.3.1 Rejestr pakietów npm

Pakiety `@nexus/*` są publikowane do rejestru npm na serwerze (Verdaccio), zasilanego wyłącznie z rejestru produkcji wewnętrznej (`docs/architecture/overview.md`, załącznik „Rejestr pakietów”, `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Pakiety npm i Python (rodzaj artefaktu `package`)”). Odrzucone warianty: GitHub Packages (limit 500 MB pakietów prywatnych, zależność promocji od GitHuba, token odczytu w każdym repozytorium) i zależności `file:` do plików `.tgz` (brak zakresów semver).

| Element | Ustalenie |
|---|---|
| Program | Verdaccio jako usługa w `<katalog rejestru npm>` (zasady serwera: narzędzie usługi w `<katalog usług>/<usługa>`); wersja przypinana przy instalacji w kroku „Rejestr pakietów (docs/architecture/overview.md, załącznik „Rejestr pakietów”)”; instalacja wymaga zgody właściciela |
| Adres | `http://<adres rejestru npm>/`, bez wystawienia w Caddy; dostęp spoza serwera wyłącznie tunelem SSH (`ssh -L 4873:<adres rejestru npm> nexus`) |
| Magazyn | `<katalog potoku>/rejestry/npm/` (właściciel: konto usługi `nexus-npm`, zapis tylko przez usługę — `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”, rozdział „Usługi wspólne (w posiadaniu `platforma`)”) |
| Zakres | `packages: '@nexus/*': { access: $all, publish: nexus-wydania }` bez `proxy` (brak łącza do npmjs.org — ochrona przed podstawieniem pakietu o tej samej nazwie w publicznym rejestrze); wszystkie inne nazwy `access: none` (pakiety publiczne instalowane bezpośrednio z npmjs.org przez pnpm) |
| Publikacja | wyłącznie `nexus-wydania przyjmij` (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”) dla składników rodzaju `package`: archiwum wersji zawiera wynik `pnpm pack` każdego pakietu; po przyjęciu do `skladniki/design/wersje/<wersja>/` program publikuje pliki `.tgz` z tokenem konta potoku (plik 0600, `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Sekrety potoku i środowisk, uprawnienia kont potoku”). CI nie ma tokenu publikacji. `npm publish --provenance` nie dotyczy (brak rejestru zewnętrznego); pochodzenie zapewnia podpis rejestru `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna” |
| Wersja npm a wersja artefaktu | artefakt w rejestrze: `<RRRRMMDD>-<GGMMSS>-<commit 8>`; pakiety npm: semver w `package.json` pakietu, podnoszony w kroku zmieniającym pakiet (rozdział „Wydanie” w plan wykonawczy `design` (poza repozytorium)); manifest wersji (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Format artefaktu”) ma pole `contracts.design.shell` = wersja semver |
| Kontrola jakości | kontrola „Źródło pakietów wewnętrznych” profilu `node` (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”): `.npmrc` zawiera `@nexus:registry=http://<adres rejestru npm>/`; `pnpm-lock.yaml` nie zawiera adresu `registry.npmjs.org` dla nazw `@nexus/*` |
| Pakiety objęte | 9 pakietów `@nexus/design-*` z wykazu w rozdziale „Wykaz nazw pakietów npm”, `@nexus/identity-client` (`docs/architecture/identity.md`), `@nexus/entitlements` (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”), `@nexus/preferences-client` (`docs/architecture/home.md`), `@nexus/billing-client`, `@nexus/api-contracts` (`docs/architecture/overview.md`, załącznik „Rejestr pakietów”) |

#### 2.3.2 Wykaz nazw pakietów npm

Jedyna dopuszczalna postać nazwy w `package.json`, instrukcjach `import` i dokumentacji; lista zamknięta (`docs/architecture/overview.md`, załącznik „Rejestr pakietów”).

| Pakiet npm | Podścieżki eksportu (`exports`) | Element niestandardowy Lit, który rejestruje | Dla kogo |
|---|---|---|---|
| `@nexus/design-tokens` | `.` (JS), `/css/tokens.css`, `/css/themes/*.css`, `/css/compat/nexus-ai.css`, `/css/compat/nexus-mail.css`, `/json/tokens.resolved.json` | — | wszystkie interfejsy, witryna |
| `@nexus/design-tailwind` | `/theme.css` | — | aplikacje na Tailwind 4 |
| `@nexus/design-fonts` | `/fonts.css`, `/woff2/*` | — | wszystkie interfejsy, witryna |
| `@nexus/design-icons` | `/react`, `/lit`, `/svg/*`, `/sprite.svg`, `/icons.json` | `nx-icon` | wszystkie interfejsy |
| `@nexus/design-styles` | `.` (`CSSStyleSheet`), `/*.css` | — | `@nexus/design-lit`, WebUI Nexus One |
| `@nexus/design-react` | `.`, `/auth`, `/styles.css` | — | interfejsy React |
| `@nexus/design-lit` | `.`, `/webui/nexus-lit.webui.js` | `nx-*` (tabela w rozdziale „Komponenty (wspólne API React i Lit)”) | WebUI Nexus One, interfejsy bez React |
| `@nexus/design-shell` | `/core`, `/theme`, `/react`, `/element`, `/theme-boot.js` | `@nexus/design-shell`, `nx-premium-required`, `nx-plan-limit`, `nx-extension-slot`, `nx-extension-result` | każda aplikacja z powłoką; `@nexus/preferences-client` (import `/theme`) |
| `@nexus/design-brand` | `/assets/<id>/*`, `/icons/app/<id>.svg`, `/manifest.json` | — | wszystkie interfejsy, witryna, budowy natywne |

Nie są nazwami pakietów i zostają: element `<nexus-shell>`, klucz `localStorage["nexus-shell-v1"]`, zdarzenie `nexus-shell-error`. Kontrola jakości w profilu `node`: `rg -n "@nexus/nexus-|from ['\"]nexus-shell" --glob '*.{ts,tsx,js,mjs,json}' --glob '!**/node_modules/**'` = 0 w każdym repozytorium; pakiety obszarów roboczych Nexus One i Nexus Mail (`@nexus/tokens`, `@nexus/styles`, `@nexus/lit`, `@nexus/react`, `@nexus/brand`, `@nexus-mail/design-system`, `@nexus-mail/brand`) wygasają w kroku „Wygaszenie”.

### 2.4 Interfejsy

#### 2.4.1 Komponenty (wspólne API React i Lit)

| Grupa | Komponenty (React / Lit) | Źródło |
|---|---|---|
| Działania | `Button` / `nx-button` (warianty: primary, secondary, ghost, danger; rozmiary sm, md, lg), `IconButton` / `nx-icon-button`, `Kbd` / `nx-kbd` | AI `Button`, `Kbd`; One `button.ts` |
| Pola | `TextField` / `nx-text-field` (przekazuje `autocomplete`, `inputmode`, `enterkeyhint` do natywnego `<input>`; w Lit pole w drzewie światła, nie w cieniu — wymóg menedżerów haseł), `PasswordField` / `nx-password-field` (przycisk „Pokaż hasło”, wklejanie dozwolone), `OneTimeCodeField` / `nx-one-time-code-field`, `Textarea` / `nx-textarea`, `Select` / `nx-select`, `Checkbox` / `nx-checkbox`, `Switch` / `nx-switch`, `Field` / `nx-field` (etykieta, opis, błąd) | AI `Input`, `Textarea`, `Select`, `Field`; One `text-field.ts`, `toggles.ts` |
| Nakładki | `Dialog` / `nx-dialog`, `Sheet` / `nx-sheet`, `Menu` + `MenuItem` / `nx-menu`, `nx-menu-item`, `Tooltip` / `nx-tooltip`, `CommandPalette` / `nx-command-palette` | AI `Dialog`, `Sheet`, `Menu`, `Tooltip`, `CommandPalette`; One `dialog.ts`, `menu.ts` |
| Dane i stany | `Card`, `Badge`, `Avatar`, `Table`, `Tabs`, `Progress`, `Spinner`, `Skeleton`, `EmptyState`, `ErrorBoundary` (React), `ToastRegion` + `useToast` / `nx-toast-region`, `Announcer` / `nx-announcer` (`aria-live`) | AI `Card`, `Badge`, `Table`, `Tabs`, `Progress`, `Skeleton`, `EmptyState`, `GranicaBledu`, `Toast`, `ObszarOgloszen`; One `card.ts`, `feedback.ts`, `tabs.ts`, `toast.ts` |
| Układ | `SidePanel` / `nx-side-panel` (zmiana szerokości klawiszami strzałek), `Stack`, `Cluster` | One `side-panel.ts` |
| Ruch | `PageTransition`, `Stagger`, hook `useReducedMotion` | AI `ui/` |
| Ekrany logowania i MFA (tylko React, podścieżka `@nexus/design-react/auth`) | rozdział „Komponenty ekranów logowania i MFA” | AI `portal/strony/Konto.tsx` w. 187–440; Nexus Mail `account-center/src/components/security-panel.tsx` |
| Plan i punkty rozszerzeń (pakiet `@nexus/design-shell`, podścieżki `/react` i `/element`; kontrakt `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Baner „brak usługi Premium” — kontrakt komponentu dla docs/architecture/design.md” i `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”) | `PremiumRequiredBanner` / `nx-premium-required`, `PlanLimitBanner` / `nx-plan-limit` (warianty `inline`, `page`, `dialog`; treść z `bannerPropsFromProblem(problem)` w `@nexus/design-shell/core` — jedyne miejsce mapowania `type` i `reason` na tekst, tabela w rozdziale „Teksty banera według `reason`”), `ExtensionSlot` / `nx-extension-slot` (punkt rozszerzenia, rozdział „Komponent slotu punktów rozszerzeń (`ExtensionSlot` / `nx-extension-slot`)”), `ExtensionResultPanel` / `nx-extension-result` (panel wyników działania ze strumienia SSE `events_url`, `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”) | nowe; nazwy Lit `nexus-premium-required` i `nexus-plan-limit` z `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Baner „brak usługi Premium” — kontrakt komponentu dla docs/architecture/design.md” zastąpione przedrostkiem `nx-` (jedna konwencja elementów) |
| Premium (ładowane tylko przy usłudze `agent` w kontekście powłoki) | `AgentStatus` / `nx-agent-status`, `BeforeAfterCompare` | AI `AgentStatus`, `BeforeAfterCompare` (przenoszą właściciele usług Premium, jeśli okażą się dziedzinowe) |

Komponenty dziedzinowe zostają w aplikacjach: `MessageList` i `Avatar` z kolorem nadawcy (Nexus Mail), `Composer`, `Turns`, `Markdown` (Nexus AI — usługa `ai`), `podglad` (Nexus AI).

#### 2.4.2 Powłoka nawigacji — kontrakt

Powłoka to pasek górny wspólny dla Nexus Home i każdej aplikacji. Ten sam kontrakt w React (`<NexusShell>`) i w Lit (`<nexus-shell>`); logika danych w `@nexus/design-shell/core` jest wspólna, więc obie wersje zachowują się identycznie.

**Źródło danych — BFF aplikacji gospodarza (`docs/architecture/overview.md`, rozdziały „Tożsamość: jeden dostawca OIDC” i „System projektowy, powłoka i rejestr aplikacji”, `docs/architecture/home.md`, rozdział „Klienci OIDC i zakresy”).** Aplikacje przeglądarkowe nie widzą tokenów OIDC (wzorzec backend-for-frontend, ciasteczko sesji `HttpOnly` na pochodzeniu aplikacji). Dlatego powłoka:

- nie wywołuje `/userinfo`, punktów wystawcy OIDC, rejestru aplikacji ani API innych aplikacji;
- nie przyjmuje i nie przechowuje tokenów (brak `getAccessToken`, brak nagłówka `Authorization`);
- pobiera wszystkie dane jednym żądaniem do **własnego pochodzenia** aplikacji: `GET /api/<id>/v1/shell/context`, gdzie `<id>` to prefiks API aplikacji gospodarza (`docs/architecture/overview.md`, załącznik „Rejestr aplikacji”; w Nexus Home `/api/home/v1/shell/context`, w Nexus Mail `/api/mail/v1/shell/context`), z ciasteczkiem sesji aplikacji `__Host-nexus_<id>_session` (`credentials: "same-origin"`); zapis motywu przez `PATCH /api/<id>/v1/shell/preferences` tego samego pochodzenia. Z prefiksem aplikacji (`docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”, rozdział „Adresy, format, opis”) domyślna ścieżka jest taka sama w każdym wariancie adresów, bo API każdej aplikacji leży pod `/api/<id>/v1/` także na wspólnym hoście (`docs/architecture/overview.md`, rozdział „Adresy (decyzja właściciela nr 1, rozstrzygnięcie wiążące 18)”).

Kto wystawia endpoint:

| Gospodarz | Implementacja `GET /api/<id>/v1/shell/context` | Implementacja `PATCH /api/<id>/v1/shell/preferences` |
|---|---|---|
| Nexus Home (`home-api`, krok „Kontekst powłoki i API wewnętrzne powłoki”) | `GET /api/home/v1/shell/context` — złożenie z rejestru `registry/apps.json`, migawki uprawnień `nexus-billing` (`plan`, `active`, `tier`, `org_id`, `services`) i `shared_preferences` (`theme`, `reduced_motion`, `language`) | `PATCH /api/home/v1/shell/preferences` — zapis w `shared_preferences`, zdarzenie `home.preferences.changed` |
| Każda inna aplikacja i usługa Premium (BFF aplikacji) | `GET /api/<id>/v1/shell/context` — przekazanie do API wewnętrznego Nexus Home `GET /api/home/v1/internal/accounts/{sub}/shell-context` (klient `nexus-<id>-service`, `client_credentials`, zakres `nexus.home.internal` — `docs/architecture/overview.md`, załącznik „Kontrakty wspólne — treść pełna”, rozdział „Uwierzytelnianie między usługami”); `sub` z sesji BFF; BFF podstawia `links.logout` = `/api/<id>/v1/auth/logout` i `user.picture_url` = `/api/<id>/v1/shell/avatar`; pamięć podręczna BFF do zdarzenia `billing.entitlements.changed` lub `home.preferences.changed`, maks. 60 s; pomocnik w `@nexus/api-contracts` / `nexus-api-contracts` (`docs/architecture/overview.md`, załącznik „Rejestr pakietów”) | `PATCH /api/<id>/v1/shell/preferences` — przekazanie do `PATCH /api/home/v1/internal/accounts/{sub}/preferences` (zakres `nexus.home.internal`) |
| Witryna (`nexus-website`) | brak — witryna nie osadza powłoki (strony publiczne bez sesji) | — |

Schemat odpowiedzi trafia do `nexus-platform/contracts/shell-context.schema.json` (kontrakt `design.shell`; plik wykonuje krok „Schemat rejestru aplikacji”, pełny schemat v1 — `docs/adr/0008-design-system-and-navigation.md`, rozdział „Schemat `ShellContext` v1 (jedyny)”), a test kontraktowy do kontroli jakości każdego repozytorium z interfejsem. Przykład dla powłoki osadzonej w Nexus Mail (konto z planem Personal Premium, wariant adresów C):

```json
{
  "context_version": 1,
  "user": { "name": "Anna Nowak", "email": "anna@nexus.mail.pl", "email_verified": true, "initials": "AN", "picture_url": "/api/mail/v1/shell/avatar" },
  "plan": "premium",
  "active": true,
  "tier": "premium",
  "paid_state": "active",
  "upgrade_to": "professional",
  "org_id": null,
  "services": ["agent", "ai", "memory", "workspace", "builder", "studio", "video", "audio", "agents"],
  "registry_version": "20261103-101500-1a2b3c4d",
  "apps": [
    { "id": "home", "product_name": "Nexus Home", "kind": "home", "category": "Tożsamość", "summary": "Konto, profil i ustawienia", "url": "https://home.danaco-nexus.pl/", "icon": "app-home", "plan": "free", "order": 0, "status": "available", "state": "available", "maintenance_message": null, "position": 0, "pinned": true },
    { "id": "mail", "product_name": "Nexus Mail", "kind": "free", "category": "Komunikacja", "summary": "Poczta z adresem @nexus.mail.pl", "url": "https://mail.danaco-nexus.pl/", "icon": "app-mail", "plan": "free", "order": 10, "status": "available", "state": "available", "maintenance_message": null, "position": 1, "pinned": true },
    { "id": "agent", "product_name": "Agent Nexus", "kind": "premium", "category": "Nexus Premium", "summary": "Jeden asystent, jedna pamięć, jeden kontekst we wszystkich aplikacjach", "url": "https://agent.danaco-nexus.pl/", "icon": "app-agent", "plan": "premium", "order": 200, "status": "available", "state": "available", "maintenance_message": null, "position": 2, "pinned": false }
  ],
  "extensions": [
    { "id": "agent.mail.summarize", "point": "mail.message.actions", "service": "agent", "label": "Podsumuj", "icon": "action-summarize", "action": { "method": "POST", "path": "/api/agent/v1/actions", "kind": "mail.summarize" } }
  ],
  "preferences": { "version": 4, "theme": "system", "reduced_motion": false, "language": "pl", "time_zone": "Europe/Warsaw", "start_app": "home", "date_format": "dd.mm.rrrr", "week_start": 1, "single_key_shortcuts": true },
  "unread_count": 3,
  "degraded": [],
  "links": { "home": "https://home.danaco-nexus.pl/", "profile": "https://home.danaco-nexus.pl/account", "security": "https://home.danaco-nexus.pl/security", "devices": "https://home.danaco-nexus.pl/devices", "billing": "https://home.danaco-nexus.pl/billing", "help": "danaco-nexus.pl/help/mail", "support": "https://home.danaco-nexus.pl/support?from=mail", "notifications": "https://home.danaco-nexus.pl/notifications", "premium": "https://home.danaco-nexus.pl/premium?from=shell", "logout": "/api/mail/v1/auth/logout" }
}
```

Zasady pól:

| Pole | Zasada |
|---|---|
| `active` | wartość `nexus_active` według `docs/architecture/overview.md`: `true` dla każdego konta potwierdzonego, nie próbnego, z obowiązującym planem; niezmiennik `plan = "premium"` — `active = true` ; powłoka nie rozgałęzia na nim logiki (rozdział „Punkt rozszerzenia Agenta Nexus w pasku powłoki (`shell.bar.agent`)”) |
| `org_id` | identyfikator organizacji (UUID) albo jawny `null`; nazwa jak w migawce uprawnień i zdarzeniach |
| `paid_state`, `upgrade_to` | stan opłacenia z migawki uprawnień i plan proponowany przy limicie — odznaka planu w menu konta i banery (`docs/adr/0008-design-system-and-navigation.md`, rozstrzygnięcie „Menu konta”) |
| `degraded` | lista źródeł niedostępnych przy składaniu kontekstu (na przykład `billing`); powłoka pokazuje dane z pamięci i nie blokuje pracy |
| `user.picture_url` | ścieżka tego samego pochodzenia (`/api/<id>/v1/shell/avatar`, BFF pośredniczy w awatarze) albo `null` |
| `services` | identyfikatory usług Premium, do których konto ma w tej chwili dostęp (wyliczone przez API uprawnień `nexus-billing`, `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”) |
| `extensions` | działania z `registry/extensions.json` (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”) dla punktów, których `requires.service` ∈ `services`; Nexus Home filtruje po stronie serwera, więc dla konta Free pole jest pustą listą i przeglądarka nie dostaje żadnego opisu działania Premium; pola: `id`, `point`, `service`, `label`, `icon`, `action` (`method`, `path`, `kind`) — `path` względna do `url` usługi z `apps[]`; pole w schemacie z kroku „Schemat rejestru aplikacji” i w trasie z kroku „Kontekst powłoki i API wewnętrzne powłoki” |
| `unread_count` | z centrum powiadomień (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”) w Nexus Home albo `null`, gdy niedostępne |
| `links.logout` | trasa wylogowania BFF gospodarza `/api/<id>/v1/auth/logout` (konwencja klientów `nexus-<id>-web`, `docs/architecture/overview.md`, rozdział „Tożsamość: jeden dostawca OIDC”); w Nexus Home `/api/home/v1/auth/logout`; zawsze ścieżka względna tego samego pochodzenia, wywoływana `POST` |
| `links.premium` | ekran oferty Nexus Premium w Nexus Home `{home}/premium?from=shell`; zaślepka `teaser` w slocie dopisuje `from=<extension_id>` (miernik lejka, `docs/adr/0014-pricing-and-funnel.md`, rozdział „Parametry źródła: `from` i `z`”) |

`ShellApp` — wpis `apps[]` (pola rejestru `docs/architecture/overview.md`, załącznik „Rejestr aplikacji”, i stan konta z `docs/architecture/home.md`):

| Pole | Typ | Źródło | Znaczenie dla powłoki |
|---|---|---|---|
| `id` | napis | rejestr (`docs/architecture/overview.md`) | identyfikator kodu składnika (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”) |
| `product_name` | napis | rejestr | nazwa w przełączniku i w pasku (nazwy ze zlecenia) |
| `kind` | `home` \| `free` \| `premium` | rejestr | sekcja panelu: `home` i `free` w „Twoje aplikacje”, `premium` w „Nexus Premium” |
| `category` | napis | rejestr | etykieta obszaru ze zlecenia (Tożsamość, Komunikacja, Internet, Dane, Organizacja, Bezpieczeństwo, Finanse, Społeczność, Wyszukiwanie, Zdjęcia, Nexus Premium); powłoka wyświetla ją jako tekst, nie rozgałęzia logiki |
| `summary` | napis | rejestr | jedno zdanie pod nazwą |
| `url` | adres `https:` | rejestr (plik etapu `urls.<etap>.json`) | cel przejścia; inne schematy odrzucane |
| `icon` | `app-<id>` | rejestr | plik `icons/app/<id>.svg` z `@nexus/design-brand` |
| `plan` | `free` \| `premium` | rejestr | minimalny plan |
| `order` | liczba | rejestr | kolejność domyślna |
| `status` | `available` \| `planned` | rejestr (ustawia budowa główna) | `planned` — pozycja pominięta (powłoka pokazuje wyłącznie `available`; decyzja właściciela 04.10.2026: nic „w przygotowaniu” — budujemy na gotowo; klient widzi wyłącznie produkty wydane) |
| `state` | `available` \| `locked` \| `maintenance` \| `hidden` | konto (`docs/architecture/home.md`) | `locked` — pozycja nie jest pokazywana osobno (konto Free widzi jedną pozycję „Nexus Premium”, rozdział „Powłoka — kierunki wizualne i rekomendacja”); `maintenance` — nieaktywna z etykietą „Przerwa techniczna”; `hidden` — pominięta |
| `position`, `pinned` | liczba, bool | konto (`docs/architecture/home.md`) | kolejność użytkownika i przypięcie w pasku wąskim |

Trasa `GET /api/home/v1/apps` służy wyłącznie interfejsowi Nexus Home i nie jest źródłem powłoki.

**Właściwości** (React: prop; Lit: właściwość JS, a dla typów prostych także atrybut w kebab-case):

| Właściwość React | Atrybut Lit | Typ | Wymagana | Znaczenie |
|---|---|---|---|---|
| `currentApp` | `current-app` | `AppId` (`"home" \| "mail" \| …`) | tak | aplikacja bieżąca: wyróżnienie w przełączniku, znak i nazwa w pasku |
| `context` | — (właściwość) | `ShellContext \| null` | nie (gdy podano `dataSource`) | dane powłoki (schemat wyżej); aplikacja może przekazać kontekst pobrany wcześniej przez siebie |
| `dataSource` | — (właściwość) | `ShellDataSource` | nie | gdy podany, powłoka sama pobiera i odświeża `context` |
| `unreadCount` | `unread-count` | `number \| null` | nie | nadpisuje `context.unread_count` (aplikacja z własnym kanałem na żywo); `null` = ukryty licznik |
| `theme` | `theme` | `"system" \| "light" \| "dark"` | nie | preferencja bieżąca (wyświetlana w menu konta); domyślnie `context.preferences.theme` |
| `status` | `status` | `"loading" \| "ready" \| "offline" \| "error"` | nie | stan danych powłoki; z `dataSource` ustawiany automatycznie |
| `problem` | — (właściwość) | `ProblemDetails \| null` | nie | ostatni problem RFC 9457 do pokazania (402 — baner Premium) |
| `searchUrl` | `search-url` | szablon URL z `{q}` | nie | domyślnie `apps[id=search].url + "?q={q}"` z kontekstu |
| `searchShortcut` | `search-shortcut` | `string` | nie | domyślnie `/`; pusty napis wyłącza skrót (aplikacje z własnym `/`) |
| `mainId` | `main-id` | `string` | nie | identyfikator `<main>` dla odnośnika „Przejdź do treści”; domyślnie `content` |
| `links` | — (właściwość) | `{ home, profile, security, devices, help, premium, notifications, logout }` | nie | nadpisuje `context.links` |
| `compact` | `compact` | `boolean` | nie | wymusza układ wąski (domyślnie według punktu przełamania `md` 768 px) |
| `agentSlot` | slot `agent` | `ReactNode` / zawartość slotu | nie | zawartość zastępująca domyślny przycisk punktu `shell.bar.agent` (rozdział „Punkt rozszerzenia Agenta Nexus w pasku powłoki (`shell.bar.agent`)”); renderowana wyłącznie przy spełnionym warunku pokazania — przy niespełnionym powłoka nie tworzy węzła slotu nawet wtedy, gdy aplikacja go podała |
| `actions` | slot `actions` | `ReactNode` / zawartość slotu | nie | przyciski aplikacji w pasku (maks. 3) |

`ShellDataSource` (tworzy `createShellDataSource(options)` z `core`):

| Opcja | Domyślnie | Znaczenie |
|---|---|---|
| `currentApp` | — (wymagana) | identyfikator aplikacji gospodarza (`docs/architecture/overview.md`, rozdział „Identyfikatory składników”); wyznacza domyślne ścieżki niżej |
| `contextUrl` | `` `/api/${currentApp}/v1/shell/context` `` | trasa kontekstu na pochodzeniu aplikacji (ścieżka względna; ta sama we wszystkich wariantach adresów z rozdziału „Adresy aplikacji — decyzja”) |
| `preferencesUrl` | `` `/api/${currentApp}/v1/shell/preferences` `` | zapis motywu; w Nexus Home `/api/home/v1/shell/preferences` (wynik tej samej reguły) |
| `logoutUrl` | `context.links.logout`, a bez kontekstu `` `/api/${currentApp}/v1/auth/logout` `` | wylogowanie BFF (`POST`) |
| `csrfHeader` | `{ "X-Nexus-Request": "1" }` | nagłówek ochrony CSRF wysyłany przy `PATCH` i `POST` (`docs/architecture/overview.md`: `X-Nexus-Request: 1` + kontrola `Origin` po stronie BFF) |
| `refreshAfterMs` | `60000` | odświeżenie przy powrocie do karty (`visibilitychange`), gdy dane starsze niż próg (wzorzec `docs/architecture/home.md`: ponowne pobranie sesji po powrocie do karty lub co 60 s) |
| `fetch` | `globalThis.fetch` | implementacja (testy) |
| `cacheKey` | `nexus-shell-v1` | klucz pamięci podręcznej powłoki w `localStorage` (rozdział „Model danych”) |

Metody: `loadContext`, `savePreferences({ theme })` (wywołuje `preferencesUrl`, zwraca nowy dokument preferencji; 412 przy niezgodnym `ETag` — ponowne pobranie i powtórzenie raz), `subscribe(listener)`. Wszystkie żądania mają `credentials: "same-origin"` i nagłówek `Accept: application/json`. Funkcja pomocnicza `reportProblem(response | problem)` publikuje zdarzenie `nexus-problem` na `window`; powłoka nasłuchuje i dla `status = 402` z `type` `wymagany-premium` albo `limit-planu` pokazuje baner pod paskiem; treść wylicza `bannerPropsFromProblem(problem)` według pola `reason` (tabela w rozdziale „Teksty banera według `reason`”). Okres próbny Premium daje pełne Premium (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Odpowiedzi 402 i pokrewne (`application/problem+json`)”), więc nie ma wartości `reason` dla próby.

Przykład użycia (React, Nexus Mail): `<NexusShell currentApp="mail" dataSource={createShellDataSource({ currentApp: "mail" })} />` wysyła `GET /api/mail/v1/shell/context`; Lit (WebUI Nexus One): `<nexus-shell current-app="one">` z `el.dataSource = createShellDataSource({ currentApp: "one" })`.

**Zdarzenia** (`CustomEvent`, `bubbles: true`, `composed: true`; React: odpowiednie wywołania zwrotne `onAppSwitch` …):

| Zdarzenie | `detail` | Anulowalne | Kiedy | Zachowanie domyślne |
|---|---|---|---|---|
| `nexus-app-switch` | `{ from, to, url }` | tak | wybór aplikacji w przełączniku | `location.assign(url)` |
| `nexus-search-submit` | `{ query }` | tak | zatwierdzenie pola wyszukiwania | `location.assign` do `searchUrl` z `{q}` (nawigacja, nie wysłanie formularza — zgodne z `form-action 'self'`) |
| `nexus-notifications-open` | `{}` | tak | przycisk powiadomień | przejście do `links.notifications` (centrum w Nexus Home) |
| `nexus-account-action` | `{ action: "profile" \| "security" \| "devices" \| "help" \| "logout" }` | tak | pozycja menu konta | przejście do adresu z `links`; `logout` — `POST` na `links.logout` (`/api/<id>/v1/auth/logout`) z nagłówkiem `X-Nexus-Request: 1`, wyczyszczenie `localStorage[cacheKey]`, przejście do `logout_url` z odpowiedzi BFF (wylogowanie u dostawcy OIDC — `docs/architecture/identity.md`) |
| `nexus-theme-change` | `{ theme }` (`system` \| `light` \| `dark`) | nie | wybór motywu w menu konta | `applyTheme(theme)` z `@nexus/design-shell/theme`, `dataSource.savePreferences({ theme })` |
| `nexus-premium-upgrade` | `{ problemType, reason, service, url }` | tak | przycisk banera 402 | przejście do `url` = `upgrade_url` problemu, a bez niego `links.premium` |
| `nexus-premium-dismiss` | `{ problemType, reason, service }` | nie | zamknięcie banera | baner ukryty do końca sesji karty dla pary (`service`, `reason`) |
| `nexus-agent-open` | `{ extensionId, from }` | tak | przycisk punktu `shell.bar.agent` (tylko przy spełnionym warunku z rozdziału „Punkt rozszerzenia Agenta Nexus w pasku powłoki (`shell.bar.agent`)”) | `location.assign(apps[id=agent].url + "?from=shell:" + currentApp)`; aplikacja może anulować i otworzyć panel Agenta z pakietu `@nexus/agent-embed` ładowanego dynamicznie (`docs/architecture/agent-nexus.md`) |
| `nexus-extension-invoke` | `{ extensionId, point, context: { app, type, id } }` | tak | wybór działania w `ExtensionSlot` | wywołanie `action` według `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”, i otwarcie `ExtensionResultPanel` (rozdział „Komponent slotu punktów rozszerzeń (`ExtensionSlot` / `nx-extension-slot`)”) |
| `nexus-session-expired` | `{ source: "context" \| "preferences" \| "logout" }` | nie | `401` z BFF | brak — aplikacja kieruje do własnego logowania BFF (`/api/<id>/v1/auth/login?return_to=`, wzorzec `docs/architecture/home.md`) |
| `nexus-shell-error` | `{ source, problem }` | nie | błąd źródła danych | stan `error` lub `offline`, dane z pamięci podręcznej |

**Elementy paska** (od lewej): odnośnik „Przejdź do treści” (widoczny przy fokusie) — przycisk przełącznika aplikacji (kafel Nexus) — znak i nazwa bieżącej aplikacji — pole wyszukiwania (w trybie wąskim przycisk otwierający pole na całą szerokość) — slot `actions` — slot `agent` (warunek z rozdziału „Punkt rozszerzenia Agenta Nexus w pasku powłoki (`shell.bar.agent`)”) — przycisk powiadomień z licznikiem — przycisk konta (awatar lub inicjały). Pod paskiem: baner 402, gdy aktywny.

#### 2.4.3 Punkt rozszerzenia Agenta Nexus w pasku powłoki (`shell.bar.agent`)

Element `shell.bar.agent` w pasku jest **elementem powłoki** `@nexus/design-shell`, a nie punktem rozszerzenia (rozstrzygnięcie „Punkty Premium w aplikacjach Free” i decyzja „Element shell.bar.agent jest elementem powłoki” w `docs/adr/0004-shared-data-and-sync.md`): nie ma wpisu w `extensions/premium.json` ani w `registry/extensions.json`, a powłoka nie wymaga dla niego deklaracji. Widoczność wynika wyłącznie z kontekstu powłoki (`plan` i `services`); otwarcie panelu Agenta dostarcza `nexus-agent` jako osobny pakiet ładowany dynamicznie (`@nexus/agent-embed`, `docs/architecture/agent-nexus.md`).

Warunek pokazania (`@nexus/design-shell/core`, funkcja `isExtensionVisible(point, context)`):

```ts
const agentAvailable =
  context.plan === "premium" &&
  context.services.includes("agent");
```

Warunek jest równoważny warunkowi `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”, i `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Punkty rozszerzeń Premium w aplikacjach Free” (`plan = premium` ∧ `active = true` ∧ usługa w `services`), bo obowiązuje niezmiennik `nexus_plan=premium ⇒ nexus_active=true`. Powłoka nie czyta `active` — jedynym źródłem dostępu jest `services`, wyliczane po stronie serwera z tej samej migawki co zakresy tokenu, a `extensions` dla konta bez usługi jest puste. Skutek dla stanów konta (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Stany konta i przejścia”):

| Stan konta (`state` z `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Stany konta i przejścia”) | `plan` | `active` | `services` zawiera `agent` | Slot `shell.bar.agent` |
|---|---|---|---|---|
| Konto próbne (`trial_account`, okres przejściowy) | `free` | `false` | nie | brak węzła |
| Konto niepotwierdzone (`unverified`) | `free` | `false` | nie | brak węzła |
| Free (`free`) | `free` | `true` | nie | brak węzła |
| Plan z AI aktywny (`plan_active`) | `premium` | `true` | tak | widoczny |
| Plan z AI anulowany do końca okresu (`plan_canceling`) | `premium` | `true` | tak | widoczny |
| Premium w okresie łaski (`premium_grace`) | `premium` | `true` | tak | widoczny |
| Członek organizacji z miejscem Premium | `premium` | `true` | tak | widoczny |
| Anulowane / wygasłe (`free`) i członek organizacji bez miejsca | `free` | `true` | nie | brak węzła |
| Zablokowane (`disabled`) | — | — | — | brak powłoki (401 — `nexus-session-expired`) |

Kombinacja `plan = "premium"` i `active = false` nie występuje (niezmiennik); gdyby BFF ją zwrócił, test kontraktowy schematu `shell-context.schema.json` odrzuca odpowiedź (reguła `if plan = premium then active = true` w schemacie z kroku „Schemat rejestru aplikacji”).

- W Free w DOM nie powstaje żaden węzeł ani pusty kontener slotu.
- `@nexus/design-shell` nie importuje żadnego kodu agenta. Kod panelu Agenta dostarcza `nexus-agent` jako osobny pakiet ładowany dynamicznie przez aplikację dopiero po zdarzeniu `nexus-agent-open`; test kontroli jakości sprawdza, że w paczce aplikacji Free nie ma modułu agenta (krok „@nexus/design-shell”).
- Wygląd: przycisk 40 × 40 px ze znakiem Agenta Nexus (kafel Night, glif w Aurora), etykieta dostępna „Agent Nexus”; efekt `--nx-effect-glow-premium` tylko tu.

##### 2.4.3.1 Komponent slotu punktów rozszerzeń (`ExtensionSlot` / `nx-extension-slot`)

Jeden komponent obsługuje wszystkie punkty aplikacji Free i Nexus Home (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”; `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Punkty rozszerzeń Premium w aplikacjach Free”). Aplikacja umieszcza wyłącznie komponent z identyfikatorem punktu i kontekstem zasobu.

| Właściwość React | Atrybut Lit | Typ | Znaczenie |
|---|---|---|---|
| `point` | `point` | napis | `id` wpisu z `extensions/premium.json` aplikacji (format `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”, `docs/adr/0004-shared-data-and-sync.md`, rozdział „Kontrakt aplikacji Free”) |
| `placement` | `placement` | `toolbar` \| `context_menu` \| `side_panel` \| `empty_state` \| `search_results` \| `dashboard_card` | układ renderowania; musi być równy `place.placement` z wpisu (test kontraktowy) |
| `contextType`, `contextId` | `context-type`, `context-id` | napisy | zasób przekazywany przez identyfikator (`message`, `draft`, `file`, …), nigdy przez treść |
| `context` | — (właściwość) | `ShellContext` | domyślnie kontekst powłoki z magazynu `@nexus/design-shell/core` |

Zbiór `placement` i jego postać w interfejsie:

| `placement` | Postać | Punkty dziś (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”) |
|---|---|---|
| `toolbar` | przyciski ikon z etykietą dostępną, maks. `max_items`; nadmiar w menu „Więcej” | `mail.message.actions`, `cloud.file.actions`, `photos.photo.actions`, `calendar.event.actions` |
| `context_menu` | pozycje `MenuItem` na końcu menu kontekstowego, oddzielone separatorem z etykietą „Nexus Premium” | — |
| `side_panel` | przycisk otwierający `SidePanel` z `ExtensionResultPanel` | `mail.compose.assist`, `one.sidepanel.agent` |
| `empty_state` | jeden przycisk drugorzędny pod treścią `EmptyState` | `one.newtab.ask` |
| `search_results` | wiersz działań nad listą wyników | `search.results.actions` |
| `dashboard_card` | `Card` w siatce panelu startowego: nagłówek „Agent Nexus”, do `max_items` przycisków działań, wynik w `ExtensionResultPanel` pod kartą | `home.dashboard.agent` |

Wartość `dashboard_card` należy do zbioru `placement` (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”): karta w siatce panelu startowego Nexus Home (`docs/architecture/home.md`, rozdział „Panel startowy i rejestr aplikacji”) ma inny układ i inną kolejność fokusu niż panel boczny.

Zachowanie — trzy tryby (`docs/adr/0008-design-system-and-navigation.md`, rozstrzygnięcie „ExtensionSlot ma trzy tryby”): **aktywny** — komponent renderuje pozycje z `context.extensions` o `extension_id` równym swojemu, gdy `isExtensionVisible` daje `true`; **`teaser`** — dla konta bez usługi i deklaracji z `free_behavior: teaser` (właściwość `declaration` z `extensions/premium.json` aplikacji) przycisk ze statycznym tekstem deklaracji i odznaką „Premium”, który wysyła `POST /api/<currentApp>/v1/premium-extension-events` (`viewed` raz na sesję karty, `activated` po kliknięciu) i przechodzi na `links.premium` z `from=<extension_id>`; **brak węzła** — przy `free_behavior: hidden` zwraca `null` (React) albo pusty szablon bez węzłów potomnych (Lit; sam element `nx-extension-slot` jest w drzewie aplikacji, ale nie ma potomków ani cienia z treścią — test sprawdza `childElementCount = 0` i `shadowRoot.childElementCount = 0`). Wybór działania wysyła zdarzenie `nexus-extension-invoke`; zachowanie domyślne wykonuje żądanie z `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”, na `new URL(action.path, apps[id=service].url)` z `credentials: "include"`, `Idempotency-Key` i `X-Nexus-Request: 1`, a odpowiedź 202 otwiera `ExtensionResultPanel` z `events_url` (`EventSource` z `withCredentials`). Problemy 402/403/429 trafiają do `reportProblem`. Skutek dla CSP aplikacji Free w wariancie C adresów: `connect-src` zawiera pochodzenia usług Premium, które rejestrują działania w punktach tej aplikacji (lista z `registry/extensions.json`, generowana przy budowie głównej), a usługi Premium odpowiadają nagłówkami CORS z `Access-Control-Allow-Credentials: true` dla tych pochodzeń (`docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”). W wariancie A wszystko leży na jednym pochodzeniu.

#### 2.4.4 Zachowanie offline i przy błędzie

| Sytuacja | Zachowanie powłoki |
|---|---|
| Pierwsze ładowanie, brak danych | szkielet paska (stała wysokość 56 px — brak przesunięć układu), przełącznik nieaktywny z opisem „Wczytywanie aplikacji” |
| Dane w pamięci podręcznej | `localStorage[cacheKey]`: `apps` (bez danych osobowych), `user.name`, `user.initials`, `plan`, `services` z czasem pobrania; bez `email`, `sub` i awatara; ważność 24 h; wyświetlane od razu, odświeżane w tle |
| `navigator.onLine === false` lub błąd sieci | stan `offline`: znacznik „Bez połączenia” przy przycisku konta; przełącznik działa z pamięci podręcznej; wyszukiwanie i powiadomienia nieaktywne z opisem; „Wyloguj” pokazuje komunikat „Wylogowanie wymaga połączenia z internetem” |
| Brak pamięci podręcznej i błąd kontekstu | przełącznik pokazuje tylko Nexus Home (adres z `links.home` przekazany przez aplikację albo stała etapu budowy) i komunikat „Nie udało się wczytać listy aplikacji. Spróbuj ponownie.” z przyciskiem ponowienia; zdarzenie `nexus-shell-error` |
| `401` z kontekstu lub zapisu preferencji | zdarzenie `nexus-session-expired`; pamięć podręczna użytkownika usuwana |
| `402` z `wymagany-premium` albo `limit-planu` (z dowolnego API aplikacji przez `reportProblem`) | `PremiumRequiredBanner` / `PlanLimitBanner` w wariancie `inline` pod paskiem, `role="status"`; tytuł i przycisk według `reason` (tabela w rozdziale „Teksty banera według `reason`”), opis = `detail` problemu, jeśli podany; przycisk „Zamknij komunikat” |
| `unread_count = null` (centrum powiadomień niedostępne) | licznik ukryty, bez komunikatu (dane nieistotne dla pracy) |
| `412` przy zapisie motywu | ponowne pobranie kontekstu i jedna ponowna próba; przy drugim błędzie toast „Nie udało się zapisać motywu. Spróbuj ponownie.”; motyw lokalny zostaje |
| Wylogowanie | czyści `localStorage[cacheKey]` przed przejściem |

##### 2.4.4.1 Teksty banera według `reason` (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdziały „Odpowiedzi 402 i pokrewne (`application/problem+json`)” i „Baner „brak usługi Premium” — kontrakt komponentu dla docs/architecture/design.md”)

`bannerPropsFromProblem(problem)` w `@nexus/design-shell/core` jest jedynym miejscem mapowania; teksty leżą w słowniku `packages/shell/src/messages/pl.ts`. `{usługa}` = `product_name` usługi `problem.service` z `context.apps`, a bez kontekstu — nazwa ze słownika zlecenia (Agent Nexus, Nexus AI, Nexus Memory, Nexus Workspace, Nexus Builder, Nexus Studio, Nexus Video, Nexus Audio, Nexus Agents). Banery nie pokazują cen (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Baner „brak usługi Premium” — kontrakt komponentu dla docs/architecture/design.md”).

| Typ problemu | `reason` | Tytuł banera | Przycisk główny — cel |
|---|---|---|---|
| `wymagany-premium` | `plan_without_ai` | „{usługa} jest w planach z Agentem Nexus.” | „Zobacz plany” — `upgrade_url` |
| `wymagany-premium` | `account_unverified` | „Potwierdź adres e-mail, aby korzystać z tej funkcji.” | „Potwierdź adres e-mail” — `upgrade_url` (ekran potwierdzenia w Nexus Home) |
| `wymagany-premium` | `account_trial` | „Konto próbne nie obejmuje tej funkcji.” | „Załóż bezpłatne konto” — `upgrade_url` (`/zaloguj` z `prompt=create`) |
| `wymagany-premium` | `subscription_ended` | „Twój plan wygasł. Twoje dane są zachowane.” | „Wznów plan” — `upgrade_url` (ekran planu w Nexus Home) |
| `wymagany-premium` | `plan_not_business` | „{funkcja} jest w planie Business.” | „Przejdź na Business” — `upgrade_url` |
| `wymagany-premium` | brak albo wartość nieznana | jak `plan_without_ai` (zgodność w przód; test migawki) | jak `plan_without_ai` |
| `limit-planu` | — (każdy plan) | `detail` problemu; pasek zużycia `used` / `limit` w jednostce `unit` (`Progress` z etykietą tekstową) | „Przejdź na {plan z `upgrade_to`}” — `upgrade_url` (decyzja właściciela 04.10.2026: propozycja wyższego planu przy każdym limicie) |

Teksty „Wznów Nexus Premium”, „Szczegóły planu” i „Zmień plan” uzupełniają kontrakt `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Baner „brak usługi Premium” — kontrakt komponentu dla docs/architecture/design.md”. Test kontraktowy: migawka renderu dla każdej z 5 wartości `reason`, wartości nieznanej i obu wariantów `limit-planu`, w React i Lit; test zależności: `@nexus/design-shell` nie zależy od `@nexus/agent*`.

#### 2.4.5 Zdarzenia publikowane przez składnik

`nexus-design` nie publikuje zdarzeń na szynę (rozstrzygnięcie „Wspólne dane i synchronizacja”): nie ma procesu serwerowego. Zdarzenie wydania (`platform.release.promoted`) publikuje potok `nexus-platform` (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”).

#### 2.4.6 Komponenty ekranów logowania i MFA

Podstawa: decyzja `docs/architecture/identity.md` „Ekrany logowania, rejestracji, MFA, zgody, odzyskiwania i limitu urządzeń należą do nexus-home” — ekran `/zaloguj` i ekrany konta należą do Nexus Home, `nexus-identity` daje wyłącznie API interakcji (`docs/architecture/identity.md`, rozdział „API interakcji logowania `/api/identity/v1` (bez tokenu) dla ekranów `/zaloguj…`”). Ekran logowania działa na hoście wystawcy (tam leży ciasteczko `__Host-nexus_id` i trasy `/api/identity/v1/*`), więc budowa Nexus Home musi dostarczyć osobny punkt wejścia na host wystawcy (rozdział „Adresy aplikacji — decyzja”; `docs/architecture/home.md`, rozdział „Ekran logowania `/zaloguj` (`apps/home-login`)”). Komponenty są prezentacyjne: nie wywołują API, dostają dane i wywołania zwrotne; wywołania `fetch` do `/api/identity/v1/*` robi kod Nexus Home.

| Komponent (`@nexus/design-react/auth`) | Pola i zachowanie | API `docs/architecture/identity.md`, którego dane obsługuje |
|---|---|---|
| `SignInForm` | `TextField` adresu: `type="email"`, `autocomplete="username webauthn"`, `name="username"`; `PasswordField`: `autocomplete="current-password"`; przycisk „Zaloguj się”; odnośniki „Nie pamiętasz hasła?”, „Załóż konto”; przycisk `PasskeyButton`; wklejanie dozwolone, brak testów poznawczych (WCAG 3.3.8) | `POST /api/identity/v1/sessions`, `GET /api/identity/v1/interactions/{id}` |
| `PasskeyButton` | „Zaloguj się kluczem dostępu”; przyjmuje opcje WebAuthn w JSON (`PublicKeyCredentialRequestOptionsJSON`), zamienia pola base64url na `ArrayBuffer`, wywołuje `navigator.credentials.get({ publicKey, mediation })`, zwraca asercję w JSON; obsługa `mediation: "conditional"` (podpowiedź klucza w polu adresu, gdy `PublicKeyCredential.isConditionalMediationAvailable` zwraca `true`); przycisk ukryty, gdy brak `window.PublicKeyCredential` | `POST /api/identity/v1/sessions/passkey/options`, `POST /api/identity/v1/sessions/passkey` |
| `MfaChallenge` | wybór metody z listy `methods` z odpowiedzi `{"next":"mfa"}`: `OneTimeCodeField` (`autocomplete="one-time-code"`, `inputmode="numeric"`, 6 cyfr, wklejanie całego kodu), „Użyj kodu zapasowego” (`autocomplete="off"`), „Użyj klucza dostępu” (`PasskeyButton` w trybie drugiego składnika); fokus na polu kodu po wejściu; błąd w `Field` przez `aria-describedby` | `POST /api/identity/v1/sessions/mfa/totp`, `…/mfa/recovery-code`, `…/mfa/passkey/options`, `…/mfa/passkey` |
| `TotpEnrollment` | kod QR (obraz z tekstem alternatywnym „Kod QR do aplikacji uwierzytelniającej”) i sekret tekstowy z przyciskiem „Kopiuj”, pole potwierdzenia `OneTimeCodeField` | `POST /api/identity/v1/sessions/mfa/enroll/totp` |
| `RecoveryCodesList` | lista kodów zapasowych, przyciski „Kopiuj wszystkie”, „Pobierz plik” (zapis po stronie Nexus Home), potwierdzenie „Zapisałem kody” | ekrany bezpieczeństwa `docs/architecture/home.md` |
| `RegistrationForm` | adres (`autocomplete="email"`), hasło (`autocomplete="new-password"`, `passwordrules="minlength: 12;"`), wskaźnik długości z polityką min. 12 znaków (`docs/architecture/identity.md`), zgoda na regulamin | `POST /api/identity/v1/registrations` |
| `PasswordResetForm`, `NewPasswordForm` | adres (`autocomplete="username"`), nowe hasło (`autocomplete="new-password"`); jednakowy komunikat po wysłaniu niezależnie od istnienia konta (audyt 06) | `POST /api/identity/v1/password-resets` |
| `ExternalProviderButtons` | przyciski Google, Microsoft, Apple, GitHub z listy włączonych dostawców; znaki dostawców w kolorach zgodnych z ich wytycznymi | `GET /api/identity/v1/external/providers`, `…/{provider}/start` |

Wymagania wspólne: wszystkie pola w drzewie światła (bez Shadow DOM — menedżery haseł), etykiety widoczne (nie tylko `placeholder`), komunikaty błędów bez ujawniania istnienia konta, cele ≥ 40 × 40 px, kolejność fokusu zgodna z kolejnością wizualną. Lit nie dostaje odpowiedników: ekrany logowania renderuje wyłącznie Nexus Home (React); Nexus One loguje przez przeglądarkowy przepływ OIDC na tych samych ekranach.

### 2.5 Model danych

Składnik nie ma bazy danych. Dane trwałe to pliki w repozytorium i dwa klucze w przeglądarce:

| Byt | Plik / miejsce | Klucz | Pola |
|---|---|---|---|
| Token | `packages/tokens/tokens/**/*.json` | ścieżka (`color.primary.600`) | `$type`, `$value`, `$description`, `$extensions.pl.danaco.oklch` |
| Para kontrastu | `packages/tokens/src/contrast-pairs.ts` | `(tekst, tło, motyw)` | wymagany stosunek (4,5 / 3,0), rola WCAG (1.4.3, 1.4.11) |
| Znak | `packages/brand/src/marks/<id>.ts` | `id` (jak identyfikator aplikacji) | `glyph` (funkcja geometrii), `gradient` (token `brand.family.*`), `point` (bool), `wordmark` (napis produktu) |
| Zasób znaku | `packages/brand/assets/manifest.json` | `<id>/<plik>` | rozmiar, format, SHA-256 |
| Pamięć podręczna powłoki (przeglądarka) | `localStorage["nexus-shell-v1"]` (właściciel: `@nexus/design-shell/core`) | — | `version`, `fetchedAt`, `registry_version`, `apps[]`, `user{name,initials}`, `plan`, `services[]` |
| Preferencje lokalne (przeglądarka) | `localStorage["nexus:preferences"]` (właściciel zapisu: `@nexus/preferences-client`, `docs/architecture/home.md`; następca `nexus:preferencje`) | — | dokument preferencji `docs/architecture/home.md` (`theme`, `reduced_motion`, `language`, …); powłoka i `theme-boot.js` tylko czytają `theme` i `reduced_motion` |

Motyw — jedno miejsce kodu i jeden klucz (wspólnie z `docs/architecture/home.md`):

| Element | Jedyne miejsce |
|---|---|
| Kod stosowania motywu (`applyTheme(theme)`, `resolveTheme`, `applyReducedMotion`, nasłuch `prefers-color-scheme`, ustawienie `data-theme` i `meta[name=theme-color]`) | `nexus-design/packages/shell/src/theme.ts`, eksport `@nexus/design-shell/theme` |
| Skrypt przed pierwszym malowaniem | `@nexus/design-shell/theme-boot.js` — czyta `localStorage["nexus:preferences"].theme` (try/catch; przy błędzie `system`) |
| Klucz `localStorage` | `nexus:preferences` (z `docs/architecture/home.md`); klucz `nexus-theme` nie powstaje; klucz `motyw` z obecnego `frontend/src/theme.ts` przejmuje jednorazowo `preferences-client` |
| Zapis preferencji i synchronizacja między kartami | `@nexus/preferences-client` (`docs/architecture/home.md`): `getPreferences`, `loadPreferences`, `BroadcastChannel('nexus-preferences')`; jego `applyTheme` jest ponownym eksportem z `@nexus/design-shell/theme` (zależność `preferences-client → design-shell`, nigdy odwrotnie) |
| Preferencja konta | `shared_preferences.theme` w Nexus Home (`docs/architecture/home.md`), wartości `system`, `light`, `dark` |

### 2.6 Zależności

| Od | Co | Rodzaj |
|---|---|---|
| `docs/architecture/overview.md` | schemat wpisu rejestru (załącznik „Rejestr aplikacji”), trasa `GET /api/<prefiks>/v1/shell/context` (rozdział „System projektowy, powłoka i rejestr aplikacji”), krok „nexus-platform/contracts/” (`problemy.json`) i krok „Schemat rejestru aplikacji” (`shell-context.schema.json`, schematy punktów rozszerzeń) w `nexus-platform/kontrakty`, kontrakt punktów rozszerzeń (załącznik „Punkty rozszerzeń Premium”) | twarda dla kroku „@nexus/design-shell” (tylko kontrakty, nie działające usługi) |
| `docs/architecture/home.md` | `GET /api/home/v1/shell/context`, `PATCH /api/home/v1/shell/preferences`, API wewnętrzne `GET /api/home/v1/internal/accounts/{sub}/shell-context` i `PATCH …/preferences` (krok „Kontekst powłoki i API wewnętrzne powłoki”), pole `extensions` w kontekście, adresy konta (`links`), pakiet `@nexus/preferences-client`, punkt wejścia ekranu `/zaloguj` na hoście wystawcy | twarda dla migracji aplikacji (kroki od „Migracja witryny” do „Migracja Nexus One”) i komponentów logowania; nie blokuje kroku „@nexus/design-shell” |
| `docs/architecture/identity.md` | API interakcji logowania (rozdział „API interakcji logowania `/api/identity/v1` (bez tokenu) dla ekranów `/zaloguj…`”), ciasteczko `__Host-nexus_id`, nagłówek `X-Nexus-Request`, pełne `redirect_uris` klientów | twarda dla komponentów logowania; miękka dla powłoki (pośrednio przez BFF) |
| `docs/architecture/billing.md`, część „Model uprawnień Free/Premium” | `type` i `reason` problemu 402 (rozdział „Odpowiedzi 402 i pokrewne (`application/problem+json`)”), kontrakt banera (rozdział „Baner „brak usługi Premium” — kontrakt komponentu dla docs/architecture/design.md”); lista usług dostępnych dla konta (`services`) | twarda jako kontrakt (przez krok „nexus-platform/contracts/”); działające API uprawnień niepotrzebne do kroku „@nexus/design-shell” |
| `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna” | rejestr npm (rozdział „Rejestr pakietów npm”), przyjęcie składnika rodzaju `package`, kontrakt `design.shell`, `wersje-narzedzi.toml`, artefakt dokumentacji | twarda dla publikacji |
| `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora” | jednostka `danaco-nexus-npm`, konto i magazyn `<katalog potoku>/rejestry/npm/` | twarda dla publikacji |
| r07 | `unread_count` w kontekście, adres centrum powiadomień | miękka (licznik ukryty bez niej) |
| r06 | adres Nexus Search z parametrem `q` | miękka |
| r09 | decyzja o stosie natywnym — wyjście `native` (React Native) albo `android` (Compose); wariant `amoled` w klientach natywnych | warunkowa |
| Zewnętrzne | Style Dictionary 5, Lit 3, React 19, Tailwind CSS 4, Storybook 10, Playwright, `@axe-core/playwright`, `@resvg/resvg-js`, Verdaccio (usługa) | biblioteki — wersje z istniejących `package.json`; Verdaccio przypinany przy instalacji |

### 2.7 Przechodzi / wydzielić / zbudować / wygasić

| Ścieżka źródłowa | Miejsce docelowe | Działanie |
|---|---|---|
| `nexus-ai/design-tokens/*.json` | `nexus-design/packages/tokens/tokens/base/`, `themes/` | przechodzi z konwersją do DTCG 2025 (wymiary jako obiekty), rozdzielenie motywów do plików |
| `nexus-ai/design-tokens/build.py`, `dist/` | — | wygasić (zastępuje Style Dictionary) |
| `nexus-ai/design-tokens/README.md`, `marka/design-system/DESIGN_SYSTEM.md`, `marka/motion/MOTION_GUIDELINES.md`, `marka/ui-kit/COMPONENT_LIBRARY.md` | `nexus-design/apps/docs/zasady/*.mdx` | przechodzi (treść), nazwy produktu zmienione z „Danaco Nexus” na „Nexus” |
| `nexus-ai/marka/logo/` (`svg/`, `zrodla/`, `LOGO_CONCEPTS.md`) | `packages/brand/src/marks/nexus.ts`, `home.ts`; dokumentacja w `apps/docs` | przechodzi; rastry generowane, nie kopiowane |
| `nexus-ai/marka/{branding,landing,prezentacja,promocja,product}` | — | zostają w `nexus-ai`/`nexus-website` jako materiały marketingowe; poza pakietem |
| `nexus-ai/frontend/src/ui/*.tsx` (28) | `packages/react/src/` | przechodzi (bez `AgentStatus`, `BeforeAfterCompare` — pakiet Premium); testy z `ui/__tests__` przechodzą |
| `nexus-ai/frontend/src/ui/ruch.css`, `ruch/*.css` | `packages/styles/src/motion.css` | przechodzi (część ogólna); tła i animacje znaku zostają w witrynie |
| `nexus-ai/frontend/src/theme.ts` | `packages/shell/src/theme.ts` (jedyne miejsce; `docs/architecture/home.md` `preferences-client` importuje) | wydzielić (zmiana `.dark` — `data-theme`, wartości `system`/`light`/`dark`, klucz `nexus:preferences`) |
| `nexus-ai/frontend/src/shell/ModuleNav.tsx` (`podzialPaska`, `splitForBottomBar`) | `packages/shell/src/core/layout.ts` | wydzielić algorytm podziału pozycji na pasek i „więcej” |
| `nexus-ai/frontend/src/portal/strony/Konto.tsx` w. 187–440 (widoki logowania, rejestracji, odzyskiwania, nowego hasła) | `packages/react/src/auth/` (wygląd i pola); logika żądań — `nexus-home` (`docs/architecture/home.md`) | wydzielić warstwę prezentacji |
| `nexus-mail/apps/account-center/src/components/security-panel.tsx` (TOTP, kody zapasowe) | `packages/react/src/auth/TotpEnrollment.tsx`, `RecoveryCodesList.tsx`; testy `security-panel.test.tsx` jako specyfikacja | wydzielić warstwę prezentacji (ekran i logika — `docs/architecture/home.md`) |
| `nexus-ai/frontend/src/ui/Icons.tsx`, `design-tokens/icons.json` | `packages/icons` | przechodzi |
| `nexus-ai/frontend/public/kroje/*.woff2`, `danaco-nexus-pl/public/kroje/cascadia.woff2` | `packages/fonts` | przechodzi |
| `nexus-one-1/nexus-design-system/packages/tokens/scripts/build.ts`, `src/formats/{css,typescript,chromium}.ts`, `src/contrast*.ts`, `src/resolve.ts` | `packages/tokens/scripts/`, `src/` | przechodzi (generator i testy kontrastu) |
| `nexus-one-1/nexus-design-system/packages/{styles,lit,react}` | `packages/{styles,lit,react}` | przechodzi i scala z komponentami Nexus AI (Lit dostaje brakujące odpowiedniki AI) |
| `nexus-one-1/nexus-design-system/packages/brand/src/*.ts` | `packages/brand/src/` | przechodzi (geometria, ICO, ICNS, macOS, rastry) |
| `nexus-one-1/nexus-design-system/apps/{gallery,storybook}` | `apps/{gallery,docs}` | przechodzi |
| `nexus-one-1/.github/workflows/nexus-design-system.yml` | kontrola jakości na serwerze (`repozytorium/wydania/budowa/kontrola-kroku.sh`, `docs/architecture/platform.md` część „Potok repozytoriów i wydań, budowa główna”) | przechodzi (kroki testów i zrzutów jako kontrole profilu `node` + zadania własne repozytorium) |
| `nexus-mail/nexus-mail/packages/design-system/src/themes.ts`, `themes.test.ts` | `packages/tokens/test/roles.test.ts` | przechodzi (test równości zestawu ról w motywach) |
| `nexus-mail/nexus-mail/packages/design-system/scripts/build-tokens.mjs` (wyjście `native`) | `packages/tokens/scripts/formats/native.ts` | przechodzi warunkowo (rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus”) |
| `nexus-mail/nexus-mail/packages/design-system/src/web/*` | `nexus-mail` (aplikacja) `packages/mail-ui` | zostaje w aplikacji Mail (komponenty dziedzinowe) |
| `nexus-mail/nexus-mail/packages/brand/scripts/build-assets.py` (BIMI, Android adaptive, iOS) | `packages/brand/scripts/` (przepisane na TS) | przechodzi (zakres formatów) |
| `danaco-nexus-pl/src/style/tokens.css`, `narzedzia/zasoby.sh` (wiersz tokenów) | zależność `@nexus/design-tokens` | wygasić kopię |
| Wartości wpisane w `nexus-one-browser/nexus/browser/resources/*/*.css.ts` | import `nexus_tokens.css` + `nexus-lit.webui.js` | zbudować podłączenie |
| — | `packages/shell` (powłoka React i Lit, `theme`), `packages/react/src/auth`, `packages/tailwind`, `tools/codemods`, znaki 8 nowych aplikacji, Nexus Premium i 9 usług; usługa `danaco-nexus-npm` (`docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”) | zbudować od nowa |
| `@nexus/tokens`, `@nexus/styles`, `@nexus/lit`, `@nexus/react`, `@nexus/brand` (obszar roboczy Nexus One), `@nexus-mail/design-system`, `@nexus-mail/brand`, `nexus-ai/design-tokens` | — | wygasić po migracji (krok „Wygaszenie”) |

### 2.8 Bezpieczeństwo i limity

| Obszar | Wymaganie | Kontrola maszynowa |
|---|---|---|
| CSP aplikacji z powłoką | powłoka działa przy `default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; img-src 'self' data:; font-src 'self'; form-action 'self'; frame-ancestors 'none'` (bez `unsafe-inline`); wszystkie żądania samej powłoki idą do pochodzenia aplikacji, więc `connect-src` nie potrzebuje innych hostów; wyjątek: wariant C adresów i aplikacja z punktami rozszerzeń — `connect-src` dopisuje pochodzenia usług Premium z `registry/extensions.json` dla punktów tej aplikacji (rozdział „Komponent slotu punktów rozszerzeń (`ExtensionSlot` / `nx-extension-slot`)”), generowane przy budowie głównej, bez symboli wieloznacznych; znaki i ikony z pakietu serwowane z pochodzenia aplikacji; awatar przez BFF; style Lit przez `adoptedStyleSheets`; `theme-boot.js` jako plik | test galerii z tą polityką w nagłówku: 0 zdarzeń `securitypolicyviolation`; rejestr żądań Playwright: 100% żądań powłoki na pochodzenie strony; dla konta Free 0 żądań do pochodzeń usług Premium |
| Tokeny | powłoka nie widzi i nie przechowuje tokenów; brak nagłówka `Authorization` | `rg -n "Authorization\|access_token\|getAccessToken\|userinfo" packages/shell/src` = 0; test Playwright: żadne żądanie powłoki nie ma nagłówka `Authorization` |
| CSRF | `PATCH` preferencji z nagłówkiem `X-Nexus-Request`; BFF sprawdza nagłówek i `Origin` (wymaganie do `docs/architecture/overview.md`/`docs/architecture/home.md`) | test jednostkowy `core/data-source.test.ts`: nagłówek obecny w każdym żądaniu zmieniającym |
| Pamięć podręczna | bez `email`, `sub` i awatara w `localStorage`; czyszczona przy wylogowaniu i 401 | test jednostkowy `core/cache.test.ts` |
| Zawartość z rejestru | nazwy i adresy renderowane jako tekst; `url` tylko `https:` (w środowisku `dev` także `http://localhost`) | test: wpis z `javascript:` odrzucony i pominięty |
| Free bez AI | slot `agent` bez węzła bez usługi `agent`; brak importu kodu agenta | test E2E w galerii + kontrola paczki (krok „@nexus/design-shell”) |
| Ekrany logowania | pola w drzewie światła, `autocomplete` zgodne z tabelą w rozdziale „Komponenty ekranów logowania i MFA”, wklejanie dozwolone | test jednostkowy `auth/*.test.tsx`: atrybuty `autocomplete` każdego pola; zdarzenie `paste` nie jest blokowane |
| Rozmiar | `@nexus/design-shell/element` ≤ 30 kB gzip (z Lit), `@nexus/design-shell/react` ≤ 12 kB gzip (bez React), `tokens.css` ≤ 12 kB gzip, `@nexus/design-lit` ≤ 45 kB gzip, `@nexus/design-react/auth` ≤ 15 kB gzip | `size-limit` w kontroli jakości |
| Łańcuch dostaw | publikacja wyłącznie przez `nexus-wydania przyjmij` (rozdział „Rejestr pakietów npm”); zależności przypięte w `pnpm-lock.yaml`; `osv-scanner` dla każdej blokady i `pnpm audit --audit-level high` (kontrola jakości `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”); zakres `@nexus` bez łącza do publicznego rejestru | kontrola jakości; kontrola `.npmrc` |
| Zasoby czcionek | wyłącznie OFL; pliki licencji w pakiecie | test obecności `*-OFL.txt` |

---

## 4. Rozwiązanie — system projektowy i nawigacja między aplikacjami

### 4.1 Rozstrzygnięcia w skrócie

| Sprawa | Rozstrzygnięcie |
|---|---|
| Jeden system | `nexus-design`: tokeny DTCG 2025 (źródło) — CSS `--nx-*`, JS/TS, JSON, Chromium, Tailwind 4; komponenty React i Lit o wspólnym API; komponenty ekranów logowania; znaki; ikony; kroje; powłoka |
| Wartości | z Nexus AI (produkcja, księga marki); mechanizmy z Nexus One i Nexus Mail (tabela w rozdziale „Konflikty wartości tokenów i rozstrzygnięcia”) |
| Motywy | tokeny `light`, `dark`, `amoled`; preferencja konta `theme` ∈ {`system`, `light`, `dark`}, domyślnie `system`; `amoled` jako wariant urządzenia |
| Nawigacja | jedna powłoka (`@nexus/design-shell`), układ „kafel i obszary” (rozdział „Powłoka — kierunki wizualne i rekomendacja”); dane wyłącznie z BFF aplikacji gospodarza (`GET /api/<id>/v1/shell/context`, domyślnie `` `/api/${currentApp}/v1/shell/context` ``); punkt `shell.bar.agent` i komponent slotu dla wszystkich punktów rozszerzeń (rozdział „Punkt rozszerzenia Agenta Nexus w pasku powłoki (`shell.bar.agent`)”) |
| Pakiety | zakres `@nexus`, rejestr npm na serwerze zasilany z rejestru produkcji wewnętrznej (rozdział „Rejestr pakietów npm”) |
| Adresy | warianty A/B/C z konsekwencjami (rozdział „Adresy aplikacji — decyzja”); rekomendacja: C (poddomeny); decyzja właściciela — rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji” (rozdział „Materiał do decyzji właściciela”) |
| Znaki | rodzina glifów na wspólnym kaflu, gradient według rodziny barw, Premium w kaflu Night z glifem w Aurora (rozdział „Znaki: warianty na Nexus Home, 10 aplikacji i Nexus Premium”) |
| Dostępność | WCAG 2.2 AA jako testy kontroli jakości (rozdział „Dostępność WCAG 2.2 AA — kryteria jako testy kontroli jakości”) |

### 4.2 Powłoka — kierunki wizualne i rekomendacja

| Kierunek | Opis | Za | Przeciw |
|---|---|---|---|
| A. Pasek kontekstu | pasek 48 px: znak aplikacji, pole wyszukiwania na środku, po prawej powiadomienia, siatka aplikacji 3 × 4, awatar | znany wzorzec, mało miejsca | wygląda jak kopia znanych pakietów biurowych; 20 ikon w jednej siatce bez porządku; nie mówi „co dostaję po założeniu konta” |
| B. Szyna boczna | stała kolumna 56 px z ikonami aplikacji po lewej, konto na dole | przełączanie jednym kliknięciem | zabiera szerokość każdej aplikacji (Mail i One mają własne panele boczne — kolizja); 10 + Premium ikon nie mieści się na niskich ekranach |
| **C. Kafel i obszary (rekomendacja)** | pasek 56 px; po lewej kafel Nexus (sygnet Nexus Home) otwiera panel z dwiema sekcjami: „Twoje aplikacje” (Nexus Home i 10 aplikacji Free, każda z etykietą obszaru ze zlecenia — pole `category` rejestru: Tożsamość, Komunikacja, Internet, Dane, Organizacja, Bezpieczeństwo, Finanse, Społeczność, Wyszukiwanie, Zdjęcia) oraz „Nexus Premium” | układ odpowiada wprost zasadzie zlecenia („Co dostaję po założeniu konta?”) i strukturze docelowej; kafel to element rozpoznawczy marki; panel nie zabiera szerokości aplikacji | panel wymaga jednego kliknięcia więcej niż szyna |

Szczegóły kierunku C:

- Panel aplikacji: okno `role="dialog"` z nagłówkiem „Twoje aplikacje”; na szerokości ≥ 768 px wysuwany pod paskiem (szerokość 360 px, siatka 3 kolumn), poniżej — arkusz na całą wysokość (lista). Każda pozycja: znak 32 px, `product_name`, etykieta `category` (styl `overline`), `summary` w opisie dostępnym. Kolejność: `position` konta, a bez niej `order` rejestru. Bieżąca aplikacja oznaczona `aria-current="page"`; pozycje `maintenance` z `aria-disabled="true"` i etykietą „Przerwa techniczna”; pozycje `planned` nie są wyświetlane.
- Sekcja Nexus Premium dla konta Free (usługi w stanie `locked`): jedna pozycja „Nexus Premium — Agent Nexus i 8 usług” prowadząca do oferty (`links.premium`), bez dziewięciu zablokowanych ikon (nie budujemy przełącznika pełnego kłódek). Dla konta z usługami w `services`: usługi z rejestru w stanie `available`.
- Gradient Aurora występuje w pasku tylko w kaflu Nexus — reszta paska w barwach powierzchni (`--nx-surface`), co zostawia aplikacjom pełną przestrzeń na własne treści.
- Wąski ekran (< 768 px): kafel, nazwa aplikacji, przycisk wyszukiwania (otwiera pole na całą szerokość), powiadomienia, konto; slot `actions` przenoszony do menu „Więcej” (algorytm `podzialPaska` z `ModuleNav.tsx`).
- Menu konta (`docs/adr/0008-design-system-and-navigation.md`, rozstrzygnięcie „Menu konta”): imię, adres, plan (nazwa planu z załącznika „Oferta, ceny i limity planów (decyzja właściciela 04.10.2026)”: „Nexus Free”, „Personal Standard”, „Personal Premium”, „Professional”, „Business”, „Ultra AI”), Profil, Bezpieczeństwo, Urządzenia, Plan i płatności (`links.billing`), Motyw (Jasny, Ciemny, Zgodny z systemem), Pomoc, Zgłoś problem (`links.support`), Wyloguj. Pozycja „Pomoc” zawsze w tym samym miejscu we wszystkich aplikacjach (WCAG 3.2.6).

### 4.3 Adresy aplikacji — decyzja

Stan wyjściowy: `danaco-nexus.pl` podaje dziś aplikację Nexus AI (`konfiguracja serwera WWW`, blok `danaco-nexus.pl`); istnieją hosty `api.`, `cloud.` (Nextcloud z `forward_auth` na ciasteczku `nexus_session` domeny nadrzędnej), `mail.` (wyłącznie `respond 404` dla certyfikatu Stalwarta, `poczta.caddy`), `test.` (przedsionek), `www.`; projekt `rozdzial-app.caddy.projekt` przenosi aplikację na `app.danaco-nexus.pl` i `test-app.danaco-nexus.pl`. Ciasteczko sesji: `nexus_session`, `HttpOnly`, `SameSite=Lax`, `Domain` z `cookie_domain` (`api/auth.py:263-275`). Wystawca OIDC: `oidc_wystawca` albo `public_url` (`oidc/tokeny.py:37-39`); adresy powrotu klientów to dziś `wystawca + ścieżka` (`oidc/klienci.py:38-39`), w `nexus-identity` — pełne `redirect_uris[]` na klienta (`docs/architecture/identity.md`, tabela `clients`). Docelowe ciasteczko sesji dostawcy: **`__Host-nexus_id`** (host-only na hoście wystawcy, `docs/architecture/identity.md`); ciasteczka sesji BFF aplikacji: `__Host-nexus_<id>_session` (wzorzec `__Host-nexus_home_session` z `docs/architecture/home.md`). Wartość produkcyjna `DANACO_NEXUS_2_OIDC_WYSTAWCA`/`DANACO_NEXUS_2_PUBLIC_URL` w konfiguracji produkcji Nexusa 1.0: NIEZNANE — do potwierdzenia przez `docs/architecture/identity.md` (sprawa „Docelowy wystawca (np. `https://konto.danaco-nexus.pl`)”; testy Nexus One używają `https://test.danaco-nexus.pl`).

Wspólne dla wszystkich wariantów (wiążące niezależnie od wyniku, `docs/architecture/overview.md`): witryna zawsze pod `danaco-nexus.pl/`, Nexus Home nigdy pod `/` domeny głównej; API każdej aplikacji pod `/api/<id>/v1/` na jej pochodzeniu, więc powłoka ma ten sam domyślny `contextUrl` (`/api/<id>/v1/shell/context`) w każdym wariancie i nie wymaga CORS ani `connect-src` do innych hostów; ekran logowania Nexus Home (`/zaloguj`, decyzja „Ekrany logowania, rejestracji, MFA, zgody, odzyskiwania i limitu urządzeń należą do nexus-home” w `docs/architecture/identity.md`) działa na hoście wystawcy; wszystkie adresy aplikacji pochodzą z plików `urls.<etap>.json` (`docs/architecture/overview.md`, załącznik „Rejestr aplikacji”) — jedyne miejsce zmiany; przedsionek repozytorium każdego składnika ma host `<id>.przedsionek.danaco-nexus.pl`, niezależny od wariantu.

| Kryterium | A. Ścieżki: `danaco-nexus.pl/<id>/` — aplikacje Free i usługi Premium bez podkatalogu `/premium/`, Nexus Home `danaco-nexus.pl/home/` | B. Wspólne pochodzenie aplikacji: `app.danaco-nexus.pl/<id>` (rozwinięcie `rozdzial-app.caddy.projekt`) | **C. Poddomena na aplikację: `<id>.danaco-nexus.pl` (rekomendacja)** |
|---|---|---|---|
| Ciasteczka sesji | sesja dostawcy `__Host-nexus_id` i sesje BFF aplikacji na tym samym hoście; ciasteczka `__Host-` mają `Path=/`, więc nazwy sesji BFF muszą się różnić (`__Host-nexus_<id>_session`) i każda aplikacja dostaje ciasteczka wszystkich pozostałych w każdym żądaniu | jak A na `app.`; sesja dostawcy na `danaco-nexus.pl` | każda aplikacja ma własne ciasteczko `__Host-nexus_<id>_session` po przepływie OIDC (kod + PKCE, `prompt=none` przy aktywnej sesji dostawcy `__Host-nexus_id` na hoście wystawcy); brak ciasteczka domeny nadrzędnej (wyjątek przejściowy: Nextcloud do czasu logowania OIDC — `docs/architecture/identity.md`/rozstrzygnięcie „Jednolite logowanie i tożsamość”) |
| Izolacja | jedno pochodzenie: XSS w dowolnej aplikacji (na przykład treść czatu, podgląd poczty) wysyła żądania do BFF Password i Wallet z ich ciasteczkami i czyta wspólny `localStorage`/IndexedDB | jak A, bez witryny | pochodzenie na aplikację: przeglądarka oddziela pamięć, ciasteczka `__Host-` i skrypty; Password i Wallet izolowane od aplikacji z treścią od osób trzecich |
| CSRF | jedno pochodzenie, `SameSite=Lax` + kontrola `Origin` | jak A | wszystkie poddomeny są tą samą witryną (`same-site`), więc `SameSite` nie chroni między aplikacjami — obowiązkowa kontrola nagłówka `Origin` i nagłówek `X-Nexus-Request` w każdym API zmieniającym (`docs/architecture/overview.md` jako kontrakt) |
| CSP | jedna polityka dla wszystkich; `connect-src 'self'` obejmuje API wszystkich aplikacji (słabsza izolacja) | jak A | polityka na aplikację; `connect-src 'self'` (powłoka przez BFF) + pochodzenia usług Premium rejestrujących działania w punktach tej aplikacji (rozdział „Komponent slotu punktów rozszerzeń (`ExtensionSlot` / `nx-extension-slot`)”, z CORS po stronie usługi); `frame-ancestors 'none'` |
| Service workers | jedno pochodzenie, zakresy `/<id>/`; obecny SW Nexus AI (`scope: "/"`, `navigateFallback: "/index.html"`) przechwytuje nawigacje innych aplikacji — wymaga przebudowy; pamięć Cache API wspólna | jak A | każda aplikacja ma własny SW z `scope: "/"`; bez kolizji; instalacja PWA każdej aplikacji osobno (osobne ikony z `@nexus/design-brand`) |
| OIDC redirect URI (konwencja `docs/architecture/overview.md`, rozdział „Tożsamość: jeden dostawca OIDC”: `<adres aplikacji>/api/<id>/v1/auth/callback`) | `danaco-nexus.pl/api/<id>/v1/auth/callback` (na przykład `danaco-nexus.pl/api/agent/v1/auth/callback` — bez `/premium/`) | `https://app.danaco-nexus.pl/api/<id>/v1/auth/callback` | `https://<id>.danaco-nexus.pl/api/<id>/v1/auth/callback` (na przykład `https://home.danaco-nexus.pl/api/home/v1/auth/callback`, `docs/architecture/home.md`); we wszystkich wariantach klienci Nexus One bez zmian (`<wystawca>/oauth/nexus-one/*`) |
| Wpływ na wystawcę | wystawca `danaco-nexus.pl` — bez zmiany | bez zmiany, jeśli trasy OIDC zostaną na `danaco-nexus.pl` | bez zmiany: `danaco-nexus.pl` kieruje `/.well-known/openid-configuration`, `/.well-known/jwks.json`, `/oauth/*`, `/userinfo`, `/api/identity/v1/*` do `nexus-identity` i `/zaloguj*` do punktu wejścia logowania Nexus Home; brak okresu podwójnego JWKS |
| Caddy | jeden blok `danaco-nexus.pl`: `handle /<id>/*` (interfejs) i `handle /api/<id>/v1/*` (API) dla 20 identyfikatorów, trasy wystawcy, witryna jako ostatni `handle`; identyfikatory nie kolidują z prefiksami witryny (`/apps`, `/premium`, `/nexus-home`, `/cennik`, `/contact`, `/help`, `/blog`, `/wiedza`, `/pages`, `/problemy`, `/download`, `/prawne`) — kontrola przez `trasy-zarezerwowane.json` witryny (`docs/architecture/website.md`) | jeden blok `app.` + blok witryny | blok na host (import wspólnych fragmentów `danaco-nexus-naglowki`); certyfikat na nazwę (HTTP-01) albo wieloznaczny (DNS-01) — sprawa „Rekordy DNS hostów wariantu poddomen i przedsionków repozytoriów oraz sposób certyfikatów” w `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”; `mail.` przejmuje webmail (certyfikat dla Stalwarta nadal odnawiany przez Caddy), `cloud.` zostaje |
| DNS | produkcja i przedsionek ekosystemu bez zmian (`danaco-nexus.pl/<id>/`, `test.danaco-nexus.pl/<id>/`); przedsionki repozytoriów: rekord `*.przedsionek.danaco-nexus.pl` | 2 rekordy (`app.`, `test-app.`) + `*.przedsionek.danaco-nexus.pl` | rekord na aplikację i etap: `<id>.danaco-nexus.pl` (produkcja), `<id>.test.danaco-nexus.pl` (przedsionek ekosystemu), `*.przedsionek.danaco-nexus.pl` (przedsionki repozytoriów, `docs/architecture/overview.md`) — blokada zewnętrzna: zakłada właściciel przed dniem 60 harmonogramu |
| SEO i witryna | aplikacje mieszają się z witryną w jednym hoście; potrzebne `noindex` na ścieżkach | rozdział jak w projekcie | rozdział naturalny; aplikacje `X-Robots-Tag: noindex` (fragment `danaco-nexus-bez-indeksu`) |
| Powłoka | `contextUrl` domyślny `/api/<id>/v1/shell/context` (API pod `/api/<id>/v1/` na wspólnym hoście, nie pod `/<id>/api/…`) | jak A | `contextUrl` domyślny `/api/<id>/v1/shell/context` — bez różnicy między wariantami |

**Rekomendacja: wariant C.** Uzasadnienie: ekosystem łączy aplikacje o skrajnie różnym profilu ryzyka (Password i Wallet obok Chat, Mail i One z treścią od osób trzecich); tylko oddzielne pochodzenia dają izolację bez polegania na braku błędów XSS w 20 repozytoriach. Koszt (CSRF przez `Origin`, rekordy DNS, certyfikaty) jest jednorazowy i opisywalny w kontraktach. Wystawca OIDC nie zmienia się, więc Nexus One i istniejące tokeny działają dalej.

Adresy docelowe przy wariancie C: `danaco-nexus.pl` — witryna, dostawca OIDC i ekran logowania (trasy wyżej); `home.danaco-nexus.pl` — Nexus Home; `<id>.danaco-nexus.pl` dla `mail`, `one` (strona produktu przeglądarki i serwer Sync), `cloud`, `photos`, `calendar`, `contacts`, `password`, `wallet`, `chat`, `search` i usług Premium (`agent`, `ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents`); przedsionek ekosystemu: `test.danaco-nexus.pl` (wystawca przedsionka) i `<id>.test.danaco-nexus.pl`; przedsionek repozytorium: `<id>.przedsionek.danaco-nexus.pl` (na przykład `mail.przedsionek.danaco-nexus.pl`, `design.przedsionek.danaco-nexus.pl` — dokumentacja komponentów, `docs/architecture/overview.md`, załącznik „Konwencja środowisk”). Adresy docelowe przy wariancie A: `danaco-nexus.pl/` — witryna; `danaco-nexus.pl/home/` — Nexus Home; `danaco-nexus.pl/<id>/` dla 10 aplikacji Free i 9 usług Premium (na przykład `danaco-nexus.pl/agent/`, nie `danaco-nexus.pl/premium/agent/` — ścieżka `/premium/<id>` należy do stron usług witryny, `docs/architecture/website.md`, decyzja „Strony aplikacji pod /apps/<id>, usług pod /premium/<id>, Nexus Home pod /nexus-home”); przedsionek ekosystemu `test.danaco-nexus.pl/<id>/`; przedsionek repozytorium jak w C. `app.danaco-nexus.pl` i ścieżki interfejsu `api.danaco-nexus.pl` — przekierowania 301/308 na nowe hosty (migracja z Nexusa 1.0 — poza planem 2.0).

Wpływ na wystawcę OIDC (styk `docs/architecture/identity.md`): bez zmiany wartości `iss`; zmiana dotyczy wyłącznie (1) pełnych `redirect_uris` na klienta (już w modelu `clients` `docs/architecture/identity.md`), (2) przeniesienia sesji dostawcy z `nexus_session` z `Domain` na `__Host-nexus_id` po przełączeniu Nextcloud na OIDC, (3) punktu wejścia ekranu `/zaloguj` na hoście wystawcy. CORS na `/userinfo` nie jest potrzebny (powłoka nie wywołuje `/userinfo`). Jeżeli `docs/architecture/identity.md` ustali, że produkcyjny wystawca to inny host niż `danaco-nexus.pl`, wybrany wariant adresów nadal obowiązuje, a zmiana wystawcy idzie jako krok migracji z podwójnym JWKS (`docs/architecture/identity.md`, sprawa „Docelowy wystawca (np. `https://konto.danaco-nexus.pl`)”).

#### 4.3.1 Materiał do decyzji właściciela (rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”)

Rozstrzyga właściciel (`docs/architecture/overview.md`, rozdział „Rozstrzygnięcia wiążące (2026-10-04)”, rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”; rozdział „Sprawy do decyzji właściciela”). Zestawienie argumentów:

| Pole | Treść |
|---|---|
| Sprawa | adresy aplikacji ekosystemu (rozstrzygnięcie „System projektowy i nawigacja między aplikacjami”) |
| Odwzorowanie oznaczeń | `design` A = `docs/architecture/overview.md` „ścieżki” (`danaco-nexus.pl/<id>`); `design` C = `docs/architecture/overview.md` „poddomeny” (`<id>.danaco-nexus.pl`); `design` B (`app.danaco-nexus.pl/<id>`) — wariant pośredni, nierekomendowany przez nikogo |
| Rekomendacje | `design` i `docs/architecture/overview.md`: poddomeny |
| Argumenty za ścieżkami | jedna domena ciasteczek i jedna sesja; brak nowych rekordów DNS i certyfikatów; `cloud.danaco-nexus.pl` zostaje dla klientów WebDAV |
| Odpowiedź na argumenty za ścieżkami | „jedna sesja” nie jest korzyścią przy BFF: każda aplikacja i tak ma własną sesję BFF po OIDC, a logowanie jednokrotne zapewnia sesja dostawcy `__Host-nexus_id` w obu wariantach; przy ścieżkach ciasteczka `__Host-` wszystkich aplikacji trafiają do każdej aplikacji, a XSS w jednej aplikacji działa na sesje pozostałych; DNS to jednorazowo 2 × 20 rekordów; WebDAV pod `cloud.` pozostaje w obu wariantach |
| Argumenty za poddomenami (`design`, `docs/architecture/overview.md`) | izolacja pochodzeń (Password, Wallet obok Chat, Mail, One); CSP i service worker na aplikację bez kolizji (obecny SW Nexus AI ma `scope: "/"`); brak kolizji tras z witryną; osobne PWA na aplikację |
| Koszt wariantu C | rekordy DNS (właściciel), certyfikaty (HTTP-01 na nazwę albo DNS-01), kontrola `Origin` + `X-Nexus-Request` w każdym API zmieniającym, punkt wejścia `/zaloguj` na hoście wystawcy |
| Koszt wariantu A | przebudowa SW Nexus AI na zakres `/ai/`; reguły Caddy dla 20 przedrostków interfejsu obok tras witryny (bez `/premium/<id>/`); słabsza izolacja trwała |
| Co zmienia się w innych zadaniach po decyzji | `docs/architecture/overview.md`: pliki `urls.production.json`, `urls.preview.json`; `docs/architecture/identity.md`: `redirect_uris` w `clients/clients.json`; `docs/architecture/platform.md`, część „Usługi serwera, środowiska, izolacja, panel operatora”: nagłówki bloków Caddy; `design`: nic (domyślny `contextUrl` jest wspólny dla wariantów); `docs/architecture/website.md`: `trasy-zarezerwowane.json` z 20 identyfikatorami |
| Nieodwracalność | po wydaniu publicznym zmiana adresów wymaga ponownej instalacji PWA, nowych `redirect_uris` i przekierowań — decyzja przed założeniem rekordów DNS i rejestru klientów (krok „Rejestr klientów i serwerów zasobów w bazie”) |

### 4.4 Znaki: warianty na Nexus Home, 10 aplikacji i Nexus Premium

Stała reguła rodziny (z `LOGO_CONCEPTS.md`, `branding.md` Nexus One i ADR-0013 Nexus Mail): kafel superelipsa n = 4,6, siatka 96 j., grubość kreski 12 j., zakończenia półkoliste, blask biel 30% — 0%, napis Figtree „nexus” Bold + nazwa produktu Medium w barwie drugorzędnej.

Znaczenie punktu wymaga nowego odczytania: w `LOGO_CONCEPTS.md` punkt = „Twoja AI”, a zlecenie mówi, że Nexus nie jest AI i Free nie ma AI. Propozycja: punkt = „Ty” — środek, wokół którego zbudowane jest środowisko (geometria bez zmian). Wtedy punkt zostaje w znaku Nexus Home, w Contacts (osoba) i w One (satelita, istniejący znak), a AI wyraża osobny znak Agenta Nexus (punkt w Aurora z poświatą na kaflu Night). Sprawa do decyzji właściciela (rozdział „Sprawy do decyzji właściciela”).

Trzy kierunki dla wariantów:

| Kierunek | Zasada | Za | Przeciw |
|---|---|---|---|
| 1. Jeden gradient, różne glify | wszystkie kafle w Aurora; aplikację rozróżnia tylko glif | najsilniejsza rodzina | w przełączniku i na ekranie telefonu 20 identycznie kolorowych kafli; rozpoznanie wyłącznie po kształcie przy 16–32 px jest słabe |
| 2. Kafel neutralny, kolor w glifie | kafel Night `#15131A` (ciemny) lub Cream `#FBF9F7` (jasny), glif w barwie rodziny; Aurora tylko dla Home i Premium | spokojny, oszczędny | zrywa z rozpoznawalnym kaflem w gradiencie (wyróżnik marki od etapu 0); słaby kontrast cienkiego glifu w barwie przy 16 px |
| **3. Gradient rodziny barw + glif rodziny (rekomendacja)** | glif z geometrii łuku; gradient według rodziny barw; Home w Aurora; Premium jako kafel Night z glifem w Aurora | kontynuuje praktykę Mail (glif) i One (własny gradient Laguna); pokrewieństwo aplikacji czytelne kolorem, aplikacja — kształtem; Premium wyraźnie inna warstwa, bez sztucznych „złotych” ozdobników | wymaga 6 nowych gradientów i testu kontrastu glifu |

Rodzina barw jest właściwością znaku w `@nexus/design-brand` (`marks/<id>.ts`, pole `gradient`), a nie rejestru: pole `category` rejestru (`docs/architecture/overview.md`) zawiera obszary ze zlecenia i służy wyłącznie jako etykieta tekstowa w panelu. Rodziny łączą aplikacje pokrewne, żeby nie tworzyć 10 gradientów dla 10 obszarów.

Gradienty rodzin barw (135°, propozycja do testu kontrastu: biały glif ≥ 3:1 na każdym przystanku, WCAG 1.4.11):

| Rodzina barw | Aplikacje (obszary ze zlecenia) | Gradient (przystanki) |
|---|---|---|
| Konto | Nexus Home (Tożsamość) | Aurora `#FF8A5B` — `#F2528F` — `#7B5CFF` — `#3BA7FF` (bez zmian) |
| Komunikacja | Mail (Komunikacja), Chat (Społeczność) | `#E5603A` — `#D63A78` — `#9E3FD0` |
| Internet | One (Internet), Search (Wyszukiwanie) | Laguna `#16DDAB` — `#12A4C9` — `#1761FF` — `#5932FF` (istniejący, ADR-0046) |
| Dane | Cloud (Dane), Photos (Zdjęcia) | `#0A6FC2` — `#2C8FE8` — `#4F6BF0` |
| Organizacja | Calendar, Contacts (Organizacja) | `#0B7A5C` — `#13996F` — `#2F8F3A` |
| Bezpieczeństwo | Password (Bezpieczeństwo) | `#2A2540` — `#4928A5` |
| Finanse | Wallet (Finanse) | `#8C5A06` — `#B07A12` — `#7A4300` |
| Premium | Nexus Premium, 9 usług | kafel Night `#15131A` — `#2A2540`, glif w Aurora |

Uwaga: przystanki Laguna `#16DDAB` i `#12A4C9` (jasna mięta i cyjan) mogą nie spełnić 3:1 z białym glifem — test w kroku „@nexus/design-brand” rozstrzyga; jeśli nie, glif One dostaje cień wewnętrzny z tokenu `brand.glyph-shadow` zamiast zmiany gradientu (znak One jest już zatwierdzony).

Glify (wszystkie z kreski 12 j. i zakończeń półkolistych; geometria w `packages/brand/src/marks/<id>.ts`):

| Id | Glif | Status |
|---|---|---|
| `home` | łuk „n” + punkt w środku okręgu (znak macierzysty) | istnieje |
| `mail` | dwa łuki w „m” | istnieje (ADR-0013) |
| `one` | pierścień „o” + punkt-satelita pod 45° | istnieje (ADR-0046) |
| `cloud` | dwa łuki o osiach R 13 i R 19 zestawione w zarys chmury na wspólnej podstawie | nowy |
| `photos` | łuk nad linią poziomu przecinającą nogi (horyzont w kadrze) | nowy |
| `calendar` | łuk skrócony do dwóch uchwytów nad poziomą belką (spięta kartka) | nowy |
| `contacts` | punkt (głowa) nad łukiem odwróconym (ramiona) | nowy |
| `password` | łuk jako kabłąk nad pełnym prostokątem o zaokrąglonych rogach | nowy |
| `wallet` | łuk obrócony o 90° jako klapka nad prostokątem | nowy |
| `chat` | łuk z jedną nogą wydłużoną i zagiętą w ogonek dymka | nowy |
| `search` | pierścień R 19 z jedną nogą pod 45° jako trzonek | nowy |
| `premium` | łuk „n” w Aurora na kaflu Night, bez punktu | nowy |
| `agent` | punkt r 6,5 w Aurora z poświatą w łuku obrysowym | nowy |
| `ai`, `memory`, `workspace`, `builder`, `studio`, `video`, `audio`, `agents` | glify w Aurora na kaflu Night według tej samej reguły; projekt w kroku „@nexus/design-brand” z właścicielami usług Premium | nowe |

Plansze kierunków 1–3 (każdy znak w 512, 64, 32 i 16 px na tle jasnym i ciemnym) powstają w kroku „@nexus/design-brand” przed akceptacją; po akceptacji generator tworzy komplet zasobów z tabeli w rozdziale „Repozytorium i moduły”.

### 4.5 Dostępność WCAG 2.2 AA — kryteria jako testy kontroli jakości

| Kryterium WCAG 2.2 | Wymaganie w `nexus-design` | Test w kontroli jakości (`nexus-design` i aplikacje) | Próg |
|---|---|---|---|
| 1.4.3 Kontrast (minimum) | tekst 4,5:1, tekst duży (≥ 24 px lub ≥ 18,66 px pogrubiony) 3:1 | `packages/tokens/test/contrast.test.ts` dla każdej pary z `contrast-pairs.ts` w `light`, `dark`, `amoled` | 0 par poniżej progu |
| 1.4.11 Kontrast elementów nietekstowych | obramowania pól (`--nx-line-control`), pierścień fokusu, wypełnienie akcentu, glif znaku na kaflu 3:1 | jak wyżej + test znaków w `packages/brand/test/contrast.test.ts` | 0 |
| 1.4.1 Użycie koloru | stany (błąd, sukces) zawsze z ikoną lub tekstem | axe `link-in-text-block`; przegląd w Storybook (reguła w dokumentacji) | 0 naruszeń axe |
| 1.4.4, 1.4.10 Zmiana rozmiaru, dopasowanie | układ bez przewijania poziomego przy 320 px i powiększeniu 200% | Playwright: szerokość 320, `document.documentElement.scrollWidth <= 320` dla każdej strony galerii i 10 tras każdej aplikacji | 0 przekroczeń |
| 1.4.12 Odstępy w tekście | brak ucięcia treści przy odstępach z kryterium | Playwright wstrzykuje arkusz odstępów; test `overflow` elementów z tekstem | 0 |
| 1.4.13 Treść przy najechaniu | `Tooltip` zamykany Esc, utrzymywany przy najechaniu na dymek | test jednostkowy React i Lit | zielony |
| 2.1.1, 2.1.2 Klawiatura, brak pułapki | każdy element powłoki i komponent obsługiwany klawiaturą; okna z pułapką fokusu zamykane Esc z powrotem fokusu | testy Playwright: przejście Tab przez powłokę i galerię, Esc w `Dialog`, `Sheet`, `Menu`, panelu aplikacji | zielony |
| 2.4.1 Pomijanie bloków | odnośnik „Przejdź do treści” pierwszym fokusowalnym elementem powłoki | test: pierwszy Tab — odnośnik; Enter — fokus na `#content` | zielony |
| 2.4.3 Kolejność fokusu | kolejność jak w rozdziale „Powłoka nawigacji — kontrakt” | test porównujący kolejność Tab z wykazem | zielony |
| 2.4.7 Widoczny fokus | pierścień 2 px, odstęp 2 px (`--nx-border-width-focus`) | axe + zrzut stanu `:focus-visible` każdego komponentu | 0 różnic |
| 2.4.11 Fokus niezasłonięty (minimum) | przyklejony pasek powłoki nie zasłania elementu z fokusem: powłoka ustawia `scroll-padding-top: var(--nx-shell-height)` | Playwright: Tab przez stronę aplikacji, `getBoundingClientRect.top >= shellHeight` dla każdego fokusowanego elementu | 0 zasłoniętych |
| 2.5.3 Etykieta w nazwie | nazwa dostępna zawiera widoczny tekst | axe `label-content-name-mismatch` | 0 |
| 2.5.7 Ruchy przeciągania | `SidePanel` zmienia szerokość także strzałkami (z Nexus One) | test jednostkowy | zielony |
| 2.5.8 Rozmiar celu (minimum) | cele ≥ 24 × 24 px; w powłoce i na ekranach logowania 40 × 40 px | Playwright: wszystkie `button, a, [role=button], input` w galerii i powłoce ≥ 24 px w obu wymiarach | 0 |
| 3.2.3, 3.2.4 Spójna nawigacja i identyfikacja | ta sama powłoka i te same etykiety we wszystkich aplikacjach | test migawki drzewa dostępności powłoki (`page.accessibility.snapshot`) identyczny w każdej aplikacji poza `current-app` | 0 różnic |
| 3.2.6 Spójna pomoc | „Pomoc” w menu konta na stałej pozycji | jak wyżej | 0 różnic |
| 3.3.1, 3.3.3 Błędy i podpowiedzi | `Field` łączy błąd przez `aria-describedby`, `aria-invalid` | test jednostkowy | zielony |
| 3.3.7 Zbędne ponowne wprowadzanie | `MfaChallenge` i `NewPasswordForm` nie każą wpisywać ponownie adresu podanego w tym samym przepływie | test jednostkowy `auth/*`: adres przekazany z kroku poprzedniego jako tekst, bez pola | zielony |
| 3.3.8 Uwierzytelnianie dostępne (minimum) | komponenty `@nexus/design-react/auth` (rozdział „Komponenty ekranów logowania i MFA”): wklejanie dozwolone, `autocomplete` dla menedżerów haseł, klucz dostępu jako alternatywa | test jednostkowy atrybutów i `paste` (krok „Komponenty ekranów logowania i MFA”) + test E2E `docs/architecture/home.md` ekranu `/zaloguj` | zielony |
| 4.1.2 Nazwa, rola, wartość | ARIA w komponentach: `Menu` (`menu`/`menuitem`), `Tabs` (`tablist`), `Switch` (`switch`), `Dialog` (`dialog`, `aria-modal`), przełącznik aplikacji (`aria-haspopup="dialog"`, `aria-expanded`) | axe na wszystkich stronach galerii (React i Lit) | 0 `serious`/`critical`/`moderate` |
| 4.1.3 Komunikaty o stanie | toasty i baner 402 w regionie `aria-live` | test: tekst pojawia się w `[aria-live]` | zielony |
| 2.3.3 Animacja z interakcji (AAA, przyjęte) | `prefers-reduced-motion` i preferencja `reduced_motion` zerują czasy | Playwright z `reducedMotion: 'reduce'`: `getComputedStyle(el).transitionDuration === '0s'` | zielony |
| Język | `lang="pl"` w aplikacjach; komponenty bez tekstu na sztywno poza słownikiem `messages/pl.ts` | axe `html-has-lang`; `rg` tekstów polskich poza słownikiem w `packages/*/src` = 0 | 0 |

Narzędzia: `@axe-core/playwright` (już w `apps/gallery/tests/visual.spec.ts` Nexus One i w `nexus-ai/frontend`), Playwright, `pa11y-ci` na trasach przedsionka każdej aplikacji (lista tras w manifeście składnika, pole `web.accessibility_paths` — `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „Format artefaktu”), Lighthouse (dostępność 100) dla witryny i Nexus Home. Progi dla aplikacji: 0 naruszeń `serious` i `critical` na liście tras; dla `nexus-design` także 0 `moderate`.

## 5. Rejestr decyzji i sprawy do decyzji właściciela

### 5.1 Rejestr decyzji przyjętych w zadaniu

| Nr | Decyzja | Uzasadnienie | Odwracalna |
|---|---|---|---|
| 1 | Wartości tokenów z Nexus AI; mechanizmy z Nexus One i Mail | Nexus AI i witryna są na produkcji publicznej z księgą marki; One i Mail nie mają publikacji | tak (minor) |
| 2 | Przedrostek `--nx-` | istnieje w Nexus One, krótki, jednoznaczny; zgodność przez warstwy `compat` | tak (major) |
| 3 | Tokeny `light`, `dark`, `amoled`; `midnight` wygaszony; preferencja konta `theme` ∈ {`system`, `light`, `dark`}, domyślnie `system`; `amoled` jako wariant urządzenia | mniejsza macierz testów; zgodność z `shared_preferences.theme` (`docs/architecture/home.md`) i `home.preferences.changed` (`docs/architecture/overview.md`) | tak |
| 4 | Odstępy klucz × 4 px, promienie i skala pisma z Nexus AI | produkcja; Mail już ma tę konwencję odstępów | tak (major) |
| 5 | Rejestr pakietów: Verdaccio na serwerze (`<adres rejestru npm>`), zasilany wyłącznie przez `nexus-wydania przyjmij`; zakres `@nexus`, nazwy `@nexus/design-*` | zgodność z rejestrem produkcji wewnętrznej `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, z `@nexus/identity-client` (`docs/architecture/identity.md`) i `@nexus/entitlements` (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”); brak limitu 500 MB i tokenów odczytu; praca bez internetu | tak — wspólna z `docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna” |
| 6 | Wspólna wersja wszystkich pakietów `nexus-design` | jedna wersja do przypięcia w `components.lock.json`; brak macierzy zgodności między pakietami | tak |
| 7 | Powłoka: kierunek C „kafel i obszary”; etykiety obszarów z pola `category` rejestru | odpowiada zasadzie zlecenia i strukturze docelowej; jedno źródło nazw obszarów (`docs/architecture/overview.md`) | tak |
| 8 | Adresy: rekomendacja — poddomena na aplikację, wystawca bez zmiany; decyzja właściciela (rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”, rozdział „Materiał do decyzji właściciela”) | izolacja pochodzeń przy różnym profilu ryzyka aplikacji | nie w praktyce po wydaniu publicznym (adresy klientów, PWA, redirect URI) |
| 9 | Free: Premium w przełączniku jako jedna pozycja oferty | bez przełącznika pełnego zablokowanych ikon; zgodne z „Free bez AI” | tak |
| 10 | Komponenty dziedzinowe (`MessageList`, `Composer`, `Markdown`) poza systemem projektowym | system nie zna dziedzin aplikacji | tak |
| 11 | Powłoka pobiera dane wyłącznie z BFF tego samego pochodzenia: `GET /api/<id>/v1/shell/context`, `PATCH /api/<id>/v1/shell/preferences`, `POST /api/<id>/v1/auth/logout` (domyślne ścieżki z `currentApp`); bez `/userinfo`, bez tokenów, bez CORS dla samej powłoki | zgodność z BFF `docs/architecture/home.md` i `docs/architecture/overview.md`, załącznik „Rejestr aplikacji” (prefiks trasy = identyfikator aplikacji, ta sama ścieżka w każdym wariancie adresów) | tak (major) |
| 12 | Wpis `ShellApp` = pola rejestru `docs/architecture/overview.md` (`product_name`, `kind` z `home`, `category`, `status` `available`/`planned`, `icon` `app-<id>`) + pola konta `docs/architecture/home.md` (`state`, `position`, `pinned`) | jeden kształt dla powłoki i panelu Nexus Home | tak (major) |
| 13 | Jedna implementacja motywu w `@nexus/design-shell/theme`; jeden klucz `localStorage` `nexus:preferences` (zapis: `@nexus/preferences-client`) | jedno miejsce kodu i jeden klucz dla wszystkich aplikacji | tak |
| 14 | Element powłoki `shell.bar.agent` widoczny przy `plan === "premium"` i usłudze `agent` w `services`; powłoka nie czyta `active` | `docs/architecture/overview.md` (niezmiennik `nexus_plan=premium ⇒ nexus_active=true`) czyni warunek równoważnym `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium”, i `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Punkty rozszerzeń Premium w aplikacjach Free” | tak |
| 15 | Komponenty ekranów logowania i MFA w `@nexus/design-react/auth`, prezentacyjne, bez wywołań API | `docs/architecture/identity.md`, decyzja „Ekrany logowania, rejestracji, MFA, zgody, odzyskiwania i limitu urządzeń należą do nexus-home”; WCAG 3.3.8 testowane w jednym miejscu | tak |
| 16 | Node 26 i pnpm 12 według `wersje-narzedzi.toml` | jedna wersja Node w profilu `node` (`docs/architecture/platform.md`, część „Potok repozytoriów i wydań, budowa główna”, rozdział „`nexus-platform/wersje-narzedzi.toml` — wersje wiążące”) | tak |
| 17 | Wiążący wykaz 9 nazw pakietów npm `@nexus/design-*` z podścieżkami (rozdział „Wykaz nazw pakietów npm”) | jedna lista dla wszystkich repozytoriów (`docs/architecture/overview.md`, załącznik „Rejestr pakietów”) | tak (przed krokiem „Repozytorium nexus-design/kod z szablonu”) |
| 18 | `shell.bar.agent` jest elementem powłoki, nie punktem rozszerzenia; `nexus-design` nie ma pliku `extensions/premium.json` | rozstrzygnięcie „Punkty Premium w aplikacjach Free”, `docs/adr/0004-shared-data-and-sync.md` (decyzja „Element shell.bar.agent jest elementem powłoki”) | tak |
| 19 | Zbiór `placement` komponentu slotu = zbiór `docs/architecture/overview.md`, załącznik „Punkty rozszerzeń Premium” (z `dashboard_card` dla `home.dashboard.agent`); trzy tryby slotu: aktywny, `teaser`, brak węzła | karta panelu startowego ma inny układ i kolejność fokusu niż panel boczny; zaślepka `teaser` z deklaracji aplikacji (`docs/adr/0008-design-system-and-navigation.md`, rozstrzygnięcie „ExtensionSlot ma trzy tryby”) | tak (minor) |
| 20 | Kontekst powłoki niesie pole `extensions` filtrowane po stronie serwera według `services` | konto Free nie dostaje opisu żadnego działania Premium; komponent slotu nie pobiera osobnego manifestu | tak (minor schematu) |
| 21 | Teksty banera 402 według `reason` z `docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Odpowiedzi 402 i pokrewne (`application/problem+json`)”, w jednej funkcji `bannerPropsFromProblem` | jedno miejsce mapowania (`docs/architecture/billing.md`, część „Model uprawnień Free/Premium”, rozdział „Baner „brak usługi Premium” — kontrakt komponentu dla docs/architecture/design.md”) | tak |
| 22 | krok „@nexus/design-shell” na kontraktach z kroków „nexus-platform/contracts/” i „Schemat rejestru aplikacji” oraz atrapie BFF, bez zależności od kroku „API 2.6 + fragment openapi/openapi.json” i kroku „Kontekst powłoki i API wewnętrzne powłoki” | powłoka gotowa przed działającymi usługami | tak |
| 23 | Dokumentacja komponentów w przedsionku repozytorium `https://design.przedsionek.danaco-nexus.pl/` | konwencja hostów `docs/architecture/overview.md`, załącznik „Konwencja środowisk” | tak |
| 24 | `links.premium` = `{home}/premium?from=shell`; zaślepka `teaser` dopisuje `from=<extension_id>` | oferta dla zalogowanego w Nexus Home, parametr `from` mierzy punkt ekosystemu (`docs/adr/0014-pricing-and-funnel.md`, rozdział „Parametry źródła: `from` i `z`”) | tak |

### 5.2 Sprawy do decyzji właściciela

| Nr | Sprawa | Warianty | Rekomendacja |
|---|---|---|---|
| 1 | Adresy aplikacji (rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji”; rozdział „Materiał do decyzji właściciela”) | A ścieżki, B `app.danaco-nexus.pl/<id>`, C poddomeny (`design`, `docs/architecture/overview.md`) | C |
| 2 | Znaczenie punktu w znaku | „Twoja AI” (stan obecny) albo „Ty — środek środowiska” | „Ty”; AI wyraża znak Agenta Nexus |
| 3 | Kierunek wariantów znaków | 1 jeden gradient, 2 kafel neutralny, 3 gradient rodziny barw | 3 |
| 4 | Wycofanie motywu `midnight` (istnieje w Nexus One i Nexus Mail) | zachować albo wycofać | wycofać |
| 5 | Rekordy DNS: `<id>.danaco-nexus.pl` i `<id>.test.danaco-nexus.pl` (jeśli C) oraz `*.przedsionek.danaco-nexus.pl` (każdy wariant) | — | do założenia przez właściciela przed dniem 60 harmonogramu (plan wykonawczy `overview` (poza repozytorium), rozdział „Ścieżka krytyczna”) |
| 6 | Wartość produkcyjna wystawcy OIDC | NIEZNANE — konfiguracja produkcji | potwierdzenie przez `docs/architecture/identity.md` (sprawa „Docelowy wystawca (np. `https://konto.danaco-nexus.pl`)”) |
| 9 | Instalacja usługi Verdaccio (`danaco-nexus-npm`) na Nexus 1.0 | zgoda albo inny rejestr npm | zgoda; krok „Rejestr pakietów (docs/architecture/overview.md, załącznik „Rejestr pakietów”)” |
| 10 | Wariant `amoled` w Nexus One i klientach natywnych jako ustawienie urządzenia | ustawienie urządzenia albo czwarta wartość preferencji konta | ustawienie urządzenia (bez zmiany schematu `shared_preferences`) |

---

## 6. Styki

| Z kim | Oddaje `design` | Oczekuje |
|---|---|---|
| `home` (`docs/architecture/home.md`) | `@nexus/design-shell` (`/react`, `/theme`, `/theme-boot.js`), komponenty `@nexus/design-react/auth`, `ExtensionSlot` z `placement` `dashboard_card` dla `home.dashboard.agent`, znak `home`, motywy, komponenty, schemat `ShellContext` v1 | `GET /api/home/v1/shell/context` i `PATCH /api/home/v1/shell/preferences` (krok „Kontekst powłoki i API wewnętrzne powłoki”); API wewnętrzne `GET /api/home/v1/internal/accounts/{sub}/shell-context` i `PATCH …/preferences` dla BFF innych aplikacji; pola `org_id`, `paid_state`, `upgrade_to`, `extensions`, `unread_count`, `degraded` i `links` (z `billing`, `support`) w kontekście; preferencja `single_key_shortcuts` (krok „Preferencja single_key_shortcuts w shared_preferences”); `preferences-client` jedynym zapisującym `nexus:preferences`; punkt wejścia ekranu `/zaloguj` na hoście wystawcy |
| `tozsamosc` (`docs/architecture/identity.md`) | wariant adresów (rozdział „Adresy aplikacji — decyzja”) i jego skutki dla `redirect_uris`; komponenty ekranów logowania i MFA (rozdział „Komponenty ekranów logowania i MFA”) zgodne z rozdziałem „API interakcji logowania `/api/identity/v1` (bez tokenu) dla ekranów `/zaloguj…`” | potwierdzenie wystawcy produkcji (sprawa „Docelowy wystawca (np. `https://konto.danaco-nexus.pl`)”); termin przełączenia Nextcloud na OIDC; opcje WebAuthn w formacie JSON z tego rozdziału |
| `platnosci`, część „Model uprawnień Free/Premium” (`docs/architecture/billing.md`) | `PremiumRequiredBanner`, `PlanLimitBanner` i `bannerPropsFromProblem` (teksty z rozdziału „Teksty banera według `reason`”); elementy Lit `nx-premium-required`, `nx-plan-limit`; element `shell.bar.agent` warunkowany `services` | stały `type` problemu 402, pola `detail`, `reason`, `service`, `upgrade_url`; zgodność listy `services` z zakresami tokenu |
| `witryna` (`docs/architecture/website.md`) | tokeny, kroje, znaki, warstwa zgodności (krok „Migracja witryny”) | wpięcie kroku „Migracja witryny” w plan witryny |
| `platforma`, część „Usługi serwera, środowiska, izolacja, panel operatora” | wymagania usługi `danaco-nexus-npm` (Verdaccio, `<adres rejestru npm>`, magazyn `<katalog potoku>/rejestry/npm/`) | instalacja i jednostka (krok „Rejestr pakietów (docs/architecture/overview.md, załącznik „Rejestr pakietów”)”); bloki Caddy według decyzji adresów |
| `platforma`, część „Potok repozytoriów i wydań, budowa główna” | wykaz pakietów z rozdziału „Wykaz nazw pakietów npm”, publikacja przez `nexus-wydania przyjmij`, test kontraktowy `shell-context.schema.json` (kontrakt `design.shell`), katalog `pliki/{chromium,webui,brand}` w wersji składnika | szablon repozytorium, kontrola jakości z kontrolą „Źródło pakietów wewnętrznych”, przyjęcie, `wersje-narzedzi.toml` (Node 26, pnpm 12), przedsionek repozytorium dla dokumentacji, lista pochodzeń usług Premium na punkt do CSP aplikacji (wariant C) |
| `docs/architecture/overview.md` (kontrakty wspólne) | lista pakietów `@nexus/design-*` (załącznik „Rejestr pakietów”), zbiór `placement` z `dashboard_card` (załącznik „Punkty rozszerzeń Premium”), schemat `ShellContext` z regułą `plan=premium ⇒ active=true` (krok „Schemat rejestru aplikacji”) | rozstrzygnięcie „Poddomeny czy ścieżki dla aplikacji” (adresy); pliki `urls.<etap>.json` (załącznik „Rejestr aplikacji”) |
| aplikacje Free, rozstrzygnięcia „Wyszukiwanie przekrojowe (Nexus Search)” i „Powiadomienia w ekosystemie Nexus” | `@nexus/design-shell`, `ExtensionSlot` (trzy tryby), komponenty, znaki, gradienty rodzin barw, kryteria WCAG dla kontroli jakości, kontrakt tras `shell/context`, `shell/preferences`, `shell/suggest`, `auth/logout` do wystawienia w BFF każdej aplikacji (`docs/adr/0008-design-system-and-navigation.md`, rozdział „Trasy BFF wymagane w każdej aplikacji z interfejsem”) | `unread_count` i adres centrum powiadomień (rozstrzygnięcie „Powiadomienia w ekosystemie Nexus”, przez Nexus Home); podpowiedzi wyszukiwania `GET /api/search/v1/internal/accounts/{sub}/suggest` (rozstrzygnięcie „Wyszukiwanie przekrojowe (Nexus Search)”); listy tras do `pa11y-ci` w manifestach; kroki „Migracja Nexus Mail” i „Migracja Nexus One” w repozytoriach `nexus-mail` i `nexus-one` |
| usługi Premium, rozstrzygnięcie „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” | element `shell.bar.agent`, `ExtensionSlot`, `ExtensionResultPanel`, znaki usług Premium, efekt `glow-premium`, kontrakt `ShellContext` dla BFF usług Premium | działania w `extensions.json` usług; CORS z `Access-Control-Allow-Credentials` dla pochodzeń aplikacji z punktami; pakiet `@nexus/agent-embed` ładowany po `nexus-agent-open`; decyzja rozstrzygnięcia „Aplikacje mobilne i desktop: jeden stos klientów ekosystemu Nexus” o formacie natywnym i `amoled`; przejęcie `AgentStatus`, `BeforeAfterCompare` |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
