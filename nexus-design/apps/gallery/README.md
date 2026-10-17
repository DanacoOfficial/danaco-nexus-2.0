# nexus-design/apps/gallery

## Cel
Strony przykładowe i testy przeglądarkowe pakietów `@nexus/design-*`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases` (kontrola jakości), właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `index.html` | strona przykładowa | krok `design.04` | tak |
| `src/` | punkt wejścia (`main.ts`) i arkusz `main.css` | krok `design.04` | tak |
| `tests/preset-tokens.spec.ts` | test Playwright: wartości `--nx-*` z klas presetu | krok `design.04` | tak |
| `react.html`, `src/react-gallery.tsx`, `src/react-gallery.css` | strona komponentów `@nexus/design-react`: przyciski, pola, przełączniki, zakładki, tabela, okno, panel, powiadomienie | krok `design.06` | tak |
| `tests/react-components.spec.ts` | test Playwright: główne działania komponentów, zero błędów konsoli, zrzuty 360 i 1280 px (jasny, ciemny) | krok `design.06` | tak |
| `lit.html`, `src/lit-gallery.ts`, `src/lit-gallery.css` | strona elementów `nx-*` z `@nexus/design-lit`: te same przykłady co strona React plus menu | krok `design.07` | tak |
| `tests/lit-components.spec.ts` | test Playwright: główne działania elementów Lit, natywne pola w drzewie światła, zero błędów konsoli, zrzuty 360 i 1280 px (jasny, ciemny) | krok `design.07` | tak |
| `auth.html`, `src/auth-gallery.tsx`, `src/auth-gallery.css`, `src/auth-states.tsx` | strona ekranów uwierzytelniania (logowanie, rejestracja, stany) | krok `design.08` | tak |
| `tests/auth.spec.ts` | test Playwright ekranów uwierzytelniania | krok `design.08` | tak |
| `tests/docs-screenshots.spec.ts` | zrzuty stron dokumentacji Storybook 360 i 1280 px | krok `design.11` | tak |
| `tests/screenshots.spec.ts` | zrzuty 360 i 1280 px (jasny, ciemny); działa po ustawieniu `SCREENSHOT_DIR` | krok `design.04` | tak |
| `shell-react.html`, `shell-lit.html`, `src/shell-react.tsx`, `src/shell-lit.ts`, `src/shell-demo.ts`, `src/shell-demo.css` | strony powłoki `@nexus/design-shell` (React i Lit): pasek w stanach z rozdz. 2.4.4, punkty rozszerzenia z `extensions/premium.json`, przyciski wywołujące API aplikacji (402 i 429); podgląd dostaje politykę CSP bez `unsafe-inline` | krok `design.10` | tak |
| `tests/shell/` | testy Playwright powłoki: atrapa BFF (`bff.ts`, odpowiedzi walidowane schematem z `contracts/`), 18 scenariuszy × React i Lit (`states.spec.ts`, `plans.spec.ts`), bezpieczeństwo (`security.spec.ts`), dostępność (`a11y.spec.ts`), zrzuty (`screenshots.spec.ts`) | krok `design.10` | tak |
| `tests/visual/pages.spec.ts`, `tests/visual/snapshots/` | regresja wizualna (projekt `visual`): strony React i Lit × motywy light, dark, amoled × szerokości 360, 768 i 1280 px, próg 0,1% pikseli; wzorce w `snapshots/` (aktualizacja: `pnpm --filter @nexus/gallery test:visual --update-snapshots`) | krok `design.11` | tak |
| `tests/a11y/gallery.spec.ts`, `tests/a11y/storybook.spec.ts` | kontrola dostępności (rozdz. 4.5): axe 0 naruszeń `serious`/`critical`/`moderate` na stronach galerii i w Storybook (historie i strony zasad) w 3 motywach, układ bez przewijania poziomego przy 320 px, rozmiar celów 24 px (z wyjątkiem odstępu), zerowe czasy przejść przy ograniczeniu ruchu | krok `design.11` | tak |
| `playwright.config.ts`, `vite.config.ts`, `tsconfig.json`, `package.json` | konfiguracja | krok `design.04` | tak |
| `dist/` | wynik budowy Vite | `vite build` | nie |

## Sprzątanie
`dist/` jest ignorowany przez git i odtwarzany przy budowie.

## Uruchomienie
`pnpm --filter @nexus/gallery test:e2e` (projekt `e2e`; budowa galerii i dokumentacji oraz serwery podglądu startują automatycznie; przeglądarkę wskazuje `PLAYWRIGHT_BROWSERS_PATH`). Zrzuty: `SCREENSHOT_DIR=<katalog> pnpm --filter @nexus/gallery test:e2e`.
