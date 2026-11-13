# @nexus/design-styles

## Cel
Jeden zestaw CSS komponentów Nexusa, wspólny dla `@nexus/design-react` i `@nexus/design-lit`. Wszystkie wartości pochodzą z tokenów `--nx-*` (`@nexus/design-tokens`); w arkuszach nie ma kolorów zapisanych wprost.

## Kto korzysta
`@nexus/design-react`, `@nexus/design-lit`, `@nexus/design-shell`, aplikacje Nexusa.

## Użycie
- Aplikacja przeglądarkowa: `import "@nexus/design-styles/styles.css"` albo pojedynczy arkusz `@nexus/design-styles/css/button.css`. Tokeny (`@nexus/design-tokens/css/tokens.css`) ładuje się osobno.
- Cień DOM (Lit): `import { createStyleSheet } from "@nexus/design-styles"` zwraca `CSSStyleSheet` do `adoptedStyleSheets`.
- Kontrakt znaczników: klasy `.nx-<komponent>`, `.nx-<komponent>__<część>`, warianty w atrybutach `data-*` (np. `data-variant`, `data-size`) i stany w atrybutach ARIA.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `src/*.css` | źródła arkuszy: reguły wspólne, ruch, przyciski, pola, nakładki, dane i stany, układ, karta agenta, porównanie | krok „@nexus/design-styles + @nexus/design-react” | tak |
| `src/shell.css`, `src/banner.css`, `src/extension.css` | pasek powłoki i przełącznik aplikacji, banery planu, slot punktów rozszerzeń i panel wyniku | krok „@nexus/design-shell” | tak |
| `src/index.ts` | `componentCss`, `bundleCss`, `createStyleSheet` | krok „@nexus/design-styles + @nexus/design-react” | tak |
| `src/generated/` | moduł z treścią arkuszy; powstaje z `src/*.css` poleceniem `pnpm generate` | generator | tak |
| `src/generator/` | generator modułu i plików `dist/*.css` | krok „@nexus/design-styles + @nexus/design-react” | tak |
| `scripts/` | `generate.ts`, `emit-css.ts` | krok „@nexus/design-styles + @nexus/design-react” | tak |
| `tests/` | kontrola braku kolorów wprost, definicji zmiennych i animacji, zgodność modułu generowanego | krok „@nexus/design-styles + @nexus/design-react” | tak |

## Sprzątanie
`dist/` powstaje z budowy i nie wchodzi do repozytorium. Po zmianie `src/*.css` uruchom `pnpm generate`.
