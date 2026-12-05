<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/design-docs/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/design-docs

## Cel
Dokumentacja Nexus Design w Storybook 10: historie komponentów `@nexus/design-react` i `@nexus/design-lit`, strony zasad systemu projektowego, przełącznik motywów jasny, ciemny i AMOLED.

## Kto korzysta
Projektanci i programiści aplikacji Nexus, agenci budowy Nexus 2.0, właściciel.

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `.storybook/` | konfiguracja Storybook (`main.ts`, `preview.tsx`, `preview.css`) |
| `stories/` | historie komponentów (`*.stories.tsx`) oraz pomocnicze widoki `lit-view.tsx` i `token-swatches.tsx` |
| `zasady/` | strony zasad w formacie MDX: system projektowy, ruch, znak (z dokumentów marki Nexus AI), tokeny i powłoka |
| `package.json`, `tsconfig.json` | konfiguracja |
| `dist/` | wynik budowy Storybook |

## Sprzątanie
`dist/` jest ignorowany przez git i odtwarzany przy budowie.

## Uruchomienie
`pnpm --filter @nexus/design-docs dev` (port 13106) albo `pnpm --filter @nexus/design-docs build`. Historie Lit są wyświetlane w Storybook dla React jako widoki szablonów `lit`, dzięki czemu obie biblioteki mają jedną kompilację i jeden przełącznik motywu.

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-docs run dev` — `NODE_OPTIONS=--disable-warning=DEP0205 storybook dev --port 13106 --no-open`
- `pnpm --filter @nexus/design-docs run build` — `NODE_OPTIONS=--disable-warning=DEP0205 storybook build --output-dir dist --quiet`
- `pnpm --filter @nexus/design-docs run typecheck` — `tsc -p tsconfig.json --noEmit`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
