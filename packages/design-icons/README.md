<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/design-icons/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/design-icons

## Cel
Jeden zestaw ikon interfejsu Nexusa: siatka 24 × 24, obszar rysunku 20 × 20 (margines 2), obrys 2 j., zakończenia i złącza zaokrąglone, kolor `currentColor`. Zestaw scala 95 ikon z biblioteki ikon Nexus AI, ikony zdefiniowane wprost w komponentach interfejsu Nexus AI (powłoka, komponenty, widok plików) oraz ikony z interfejsów Nexus One. Duplikaty (ta sama figura pod różnymi nazwami) zostały usunięte; dawne nazwy zapisano w polu `aliases` w `icons.json`.

## Kto korzysta
Wszystkie interfejsy Nexusa i witryna.

| Zastosowanie | Import |
|---|---|
| React 19 | `import { IconCheck, Icon } from "@nexus/design-icons/react"` (`<Icon name="check" />`, właściwości `size`, `title`) |
| Lit 3 | `import "@nexus/design-icons/lit"` i `<nx-icon name="check" size="20" label="Gotowe">` |
| Statyczny SVG | `@nexus/design-icons/svg/check.svg` |
| Sprite | `<use href="…/sprite.svg#nx-icon-check">` |
| Wykaz | `@nexus/design-icons/icons.json` (nazwa, kategoria, opis, pochodzenie, dawne nazwy) |

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `svg/*.svg` | źródło ikon, jedna ikona na plik |
| `icons.json` | wykaz ikon z kategoriami, opisami i dawnymi nazwami |
| `sprite.svg` | sprite generowany z `svg/` |
| `src/generated/` | dane ikon i komponenty React generowane z `svg/` |
| `src/generator/` | wczytanie wykazu, kontrola ikon, sprite, moduły generowane |
| `src/react/`, `src/lit/` | komponenty React i element `nx-icon` |
| `src/svg.ts`, `src/names.ts` | parser SVG i nazwy ikon |
| `scripts/generate.ts` | polecenie generujące |
| `tests/` | testy pakietu |
| `dist/` | wynik budowy (`pnpm build`) |

 Nową ikonę dodaje się plikiem w `svg/` (obrys 2, siatka 24, `currentColor`, tylko elementy `path`, `circle`, `rect`, `line`, `polyline`, `polygon`, `ellipse`), wpisem w `icons.json` i poleceniem `generate`; test kontroluje spójność.

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-icons run generate` — `node scripts/generate.ts`
- `pnpm --filter @nexus/design-icons run build` — `tsc -p tsconfig.build.json`
- `pnpm --filter @nexus/design-icons run typecheck` — `tsc -p tsconfig.json --noEmit`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
