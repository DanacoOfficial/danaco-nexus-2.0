<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/design-styles/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/design-styles

## Cel
Jeden zestaw CSS komponentów Nexusa, wspólny dla `@nexus/design-react` i `@nexus/design-lit`. Wszystkie wartości pochodzą z tokenów `--nx-*` (`@nexus/design-tokens`); w arkuszach nie ma kolorów zapisanych wprost.

## Kto korzysta
`@nexus/design-react`, `@nexus/design-lit`, `@nexus/design-shell`, aplikacje Nexusa.

## Użycie
- Aplikacja przeglądarkowa: `import "@nexus/design-styles/styles.css"` albo pojedynczy arkusz `@nexus/design-styles/css/button.css`. Tokeny (`@nexus/design-tokens/css/tokens.css`) ładuje się osobno.
- Cień DOM (Lit): `import { createStyleSheet } from "@nexus/design-styles"` zwraca `CSSStyleSheet` do `adoptedStyleSheets`.
- Kontrakt znaczników: klasy `.nx-<komponent>`, `.nx-<komponent>__<część>`, warianty w atrybutach `data-*` (na przykład `data-variant`, `data-size`) i stany w atrybutach ARIA.

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `src/*.css` | źródła arkuszy: reguły wspólne, ruch, przyciski, pola, nakładki, dane i stany, układ, karta agenta, porównanie |
| `src/shell.css`, `src/banner.css`, `src/extension.css` | pasek powłoki i przełącznik aplikacji, banery planu, slot punktów rozszerzeń i panel wyniku |
| `src/index.ts` | `componentCss`, `bundleCss`, `createStyleSheet` |
| `src/generated/` | moduł z treścią arkuszy; powstaje z `src/*.css` poleceniem `pnpm generate` |
| `src/generator/` | generator modułu i plików `dist/*.css` |
| `scripts/` | `generate.ts`, `emit-css.ts` |
| `tests/` | kontrola braku kolorów wprost, definicji zmiennych i animacji, zgodność modułu generowanego |

## Sprzątanie
`dist/` powstaje z budowy i nie wchodzi do repozytorium. Po zmianie `src/*.css` uruchom `pnpm generate`.

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-styles run generate` — `node scripts/generate.ts`
- `pnpm --filter @nexus/design-styles run build` — `node scripts/generate.ts && tsc -p tsconfig.build.json && node scripts/emit-css.ts`
- `pnpm --filter @nexus/design-styles run typecheck` — `tsc -p tsconfig.json --noEmit`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
