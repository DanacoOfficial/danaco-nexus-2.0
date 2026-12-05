<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/design-gallery/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/design-gallery

## Cel
Strony przykładowe i testy przeglądarkowe pakietów `@nexus/design-*`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases` (kontrola jakości), właściciel.

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `index.html` | strona przykładowa |
| `src/` | punkt wejścia (`main.ts`) i arkusz `main.css` |
| `tests/preset-tokens.spec.ts` | test Playwright: wartości `--nx-*` z klas presetu |
| `react.html`, `src/react-gallery.tsx`, `src/react-gallery.css` | strona komponentów `@nexus/design-react`: przyciski, pola, przełączniki, zakładki, tabela, okno, panel, powiadomienie |
| `tests/react-components.spec.ts` | test Playwright: główne działania komponentów, zero błędów konsoli, zrzuty 360 i 1280 px (jasny, ciemny) |
| `lit.html`, `src/lit-gallery.ts`, `src/lit-gallery.css` | strona elementów `nx-*` z `@nexus/design-lit`: te same przykłady co strona React plus menu |
| `tests/lit-components.spec.ts` | test Playwright: główne działania elementów Lit, natywne pola w drzewie światła, zero błędów konsoli, zrzuty 360 i 1280 px (jasny, ciemny) |
| `auth.html`, `src/auth-gallery.tsx`, `src/auth-gallery.css`, `src/auth-states.tsx` | strona ekranów uwierzytelniania (logowanie, rejestracja, stany) |
| `tests/auth.spec.ts` | test Playwright ekranów uwierzytelniania |
| `tests/docs-screenshots.spec.ts` | zrzuty stron dokumentacji Storybook 360 i 1280 px |
| `tests/screenshots.spec.ts` | zrzuty 360 i 1280 px (jasny, ciemny); działa po ustawieniu `SCREENSHOT_DIR` |
| `shell-react.html`, `shell-lit.html`, `src/shell-react.tsx`, `src/shell-lit.ts`, `src/shell-demo.ts`, `src/shell-demo.css` | strony powłoki `@nexus/design-shell` (React i Lit): pasek w stanach z rozdziału „Zachowanie offline i przy błędzie” architektury design, punkty rozszerzenia z `extensions/premium.json`, przyciski wywołujące API aplikacji (402 i 429); podgląd dostaje politykę CSP bez `unsafe-inline` |
| `tests/shell/` | testy Playwright powłoki: atrapa BFF (`bff.ts`, odpowiedzi walidowane schematem z `contracts/`), 18 scenariuszy × React i Lit (`states.spec.ts`, `plans.spec.ts`), bezpieczeństwo (`security.spec.ts`), dostępność (`a11y.spec.ts`), zrzuty (`screenshots.spec.ts`) |
| `tests/visual/pages.spec.ts`, `tests/visual/snapshots/` | regresja wizualna (projekt `visual`): strony React i Lit × motywy light, dark, amoled × szerokości 360, 768 i 1280 px, próg 0,1% pikseli; wzorce w `snapshots/` (aktualizacja: `pnpm --filter @nexus/design-gallery test:visual --update-snapshots`) |
| `tests/a11y/gallery.spec.ts`, `tests/a11y/storybook.spec.ts` | kontrola dostępności (rozdział „Dostępność WCAG 2.2 AA — kryteria jako testy kontroli jakości” architektury design): axe 0 naruszeń `serious`/`critical`/`moderate` na stronach galerii i w Storybook (historie i strony zasad) w 3 motywach, układ bez przewijania poziomego przy 320 px, rozmiar celów 24 px (z wyjątkiem odstępu), zerowe czasy przejść przy ograniczeniu ruchu |
| `playwright.config.ts`, `vite.config.ts`, `tsconfig.json`, `package.json` | konfiguracja |
| `dist/` | wynik budowy Vite |

## Sprzątanie
`dist/` jest ignorowany przez git i odtwarzany przy budowie.

## Uruchomienie
`pnpm --filter @nexus/design-gallery test:e2e` (projekt `e2e`; budowa galerii i dokumentacji oraz serwery podglądu startują automatycznie; przeglądarkę wskazuje `PLAYWRIGHT_BROWSERS_PATH`). Zrzuty: `SCREENSHOT_DIR=<katalog> pnpm --filter @nexus/design-gallery test:e2e`.

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-gallery run dev` — `vite`
- `pnpm --filter @nexus/design-gallery run build` — `vite build`
- `pnpm --filter @nexus/design-gallery run preview` — `vite preview --port 4173 --strictPort`
- `pnpm --filter @nexus/design-gallery run typecheck` — `tsc -p tsconfig.json --noEmit`
- `pnpm --filter @nexus/design-gallery run test:e2e` — `playwright test --project=e2e`
- `pnpm --filter @nexus/design-gallery run test:visual` — `playwright test --project=visual`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
