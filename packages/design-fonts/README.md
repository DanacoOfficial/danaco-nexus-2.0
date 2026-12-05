<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/design-fonts/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# @nexus/design-fonts

## Cel
Kroje interfejsów Nexusa: Inter Variable (interfejs i tekst), Figtree (nagłówki), Cascadia Code (kod). Pliki to zmienne podzbiory woff2 z łacińskimi znakami i polskimi znakami diakrytycznymi, na licencji SIL OFL 1.1.

## Kto korzysta
Wszystkie interfejsy Nexusa i witryna: `import "@nexus/design-fonts/fonts.css"`; pliki dostępne także pod `@nexus/design-fonts/woff2/*`.

## Wykaz
| Plik/katalog | Rola |
|---|---|
| `fonts.css` | deklaracje `@font-face` (`font-display: swap`, `unicode-range`) |
| `woff2/inter.woff2` | Inter Variable 4.001, oś `wght` 400–600 |
| `woff2/figtree.woff2` | Figtree 2.002, oś `wght` 500–800 |
| `woff2/cascadia.woff2` | Cascadia Code 2407.024, oś `wght` 200–700 |
| `OFL.txt` | noty autorskie i licencja SIL OFL 1.1 |
| `tests/` | testy pakietu |
| `package.json` | manifest pakietu |

 Nowy krój albo podzbiór dopisuje się do `fonts.css` i do wykazu.

## Wymagania
Node.js 26 (`>=26 <27`), pnpm 12, zależności zainstalowane w korzeniu repozytorium (`pnpm install`).

## Polecenia
- `pnpm --filter @nexus/design-fonts run typecheck` — `tsc -p tsconfig.json --noEmit`

## Zmienne środowiska
Brak; konfiguracja nie zależy od środowiska.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
