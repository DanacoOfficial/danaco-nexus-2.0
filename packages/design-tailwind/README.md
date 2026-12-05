<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/design-tailwind/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/design-tailwind

## Cel
Preset Tailwind CSS 4 dla Nexusa. Plik `theme.css` importuje tokeny `--nx-*` z `@nexus/design-tokens` i mapuje je na zmienne motywu Tailwinda, dzięki czemu klasy takie jak `bg-app`, `text-fg`, `rounded-md` i `p-4` czytają wartości z tokenów i zmieniają się razem z motywem (`data-theme` albo preferencja systemu).

## Kto korzysta
Aplikacje Nexusa zbudowane na Tailwindzie 4 oraz galeria `apps/design-gallery`.

## Użycie
```css
@import "tailwindcss";
@import "@nexus/design-tailwind/theme.css";
```

## Mapowanie
| Przestrzeń Tailwinda | Źródło | Przykładowe klasy |
|---|---|---|
| `--color-*` | role semantyczne (`--nx-app`, `--nx-fg`, `--nx-line` …), palety `--nx-color-*`, kolory marki | `bg-app`, `text-fg`, `border-line`, `bg-primary-600` |
| `--background-image-*` | gradienty marki | `bg-aurora` |
| `--spacing` i `--spacing-role-*` | `--nx-space-1` jako jednostka bazowa, role odstępów | `p-4`, `gap-role-stack` |
| `--radius-*` | `--nx-radius-*` | `rounded-md`, `rounded-pill` |
| `--shadow-*` | `--nx-elevation-*`, `--nx-effect-*` | `shadow-raised`, `shadow-glass` |
| `--font-*`, `--text-*`, `--font-weight-*`, `--leading-*`, `--tracking-*` | `--nx-font-*` | `font-heading`, `text-md`, `font-semibold` |
| `--ease-*`, `--default-transition-*` | `--nx-easing-*`, `--nx-duration-base` | `ease-standard`, `transition-colors` |
| `--blur-*`, `--opacity-*`, `--z-index-*` | `--nx-blur-*`, `--nx-opacity-*`, `--nx-z-*` | `backdrop-blur-md`, `opacity-disabled`, `z-modal` |
| `--container-*`, `--max-width-prose` | `--nx-layout-*` | `max-w-chat`, `w-sidebar` |
| `--breakpoint-*` | literały równe `--nx-breakpoint-*` (zapytania mediów nie przyjmują `var()`), zgodność sprawdza test | `md:p-2` |
| `text-style-*` | style tekstu `--nx-text-style-*` wraz z odstępem liter | `text-style-h1`, `text-style-body` |

Preset usuwa domyślne kolory, promienie, cienie, kroje, rozmiary pisma, krzywe i rozmycia Tailwinda, żeby w interfejsie nie pojawiły się wartości spoza systemu projektowego. Tokeny bez odpowiednika w motywie Tailwinda (czasy i opóźnienia ruchu, rozmiary ikon i kontrolek, grubości obrysu) pozostają dostępne przez `var(--nx-*)` albo składnię `h-(--nx-control-md)`.

Wariant `dark:` obejmuje `data-theme="dark"`, `data-theme="amoled"` oraz preferencję systemu, gdy `data-theme` nie jest ustawiony.

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `README.md` | opis pakietu |
| `package.json`, `tsconfig.json` | konfiguracja pakietu i testów |
| `theme.css` | preset: import tokenów, wariant `dark`, mapowanie na zmienne Tailwinda |
| `tests/` | testy: kompilacja klas, pokrycie tokenów, zgodność punktów przerwania |

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-tailwind run typecheck` — `tsc -p tsconfig.json --noEmit`
- `pnpm --filter @nexus/design-tailwind run test` — `vitest run --config ../../tools/design-config/vitest.config.ts packages/design-tailwind`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
