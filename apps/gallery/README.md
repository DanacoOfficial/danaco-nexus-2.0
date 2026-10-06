# nexus-design/apps/gallery

## Cel
Strony przykładowe i testy przeglądarkowe pakietów `@nexus/design-*`. Dziś: strona z klasami Tailwinda z presetu `@nexus/design-tailwind` i test `getComputedStyle` w motywach light, dark i amoled.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform` (bramka), właściciel.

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
| `tests/screenshots.spec.ts` | zrzuty 360 i 1280 px (jasny, ciemny); działa po ustawieniu `SCREENSHOT_DIR` | krok `design.04` | tak |
| `playwright.config.ts`, `vite.config.ts`, `tsconfig.json`, `package.json` | konfiguracja | krok `design.04` | tak |
| `dist/` | wynik budowy Vite | `vite build` | nie |

## Sprzątanie
`dist/` jest ignorowany przez git i odtwarzany przy budowie.

## Uruchomienie
`pnpm --filter @nexus/gallery test:e2e` (budowa i serwer podglądu startują automatycznie; przeglądarkę wskazuje `PLAYWRIGHT_BROWSERS_PATH`). Zrzuty: `SCREENSHOT_DIR=<katalog> pnpm --filter @nexus/gallery test:e2e`.
