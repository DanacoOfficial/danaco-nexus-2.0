<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tools/home-site-content/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tools/home-site-content

## Cel
Przygotowanie treści centrum pomocy do budowy witryny: przejście z dzisiejszego eksportu portalu (`wersja: 1`) na kontrakt `version: 2` i zapis wejść budowy.

## Kto korzysta
Budowa witryny (`pnpm run build`, `build:both`), potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `adapter.mjs` | eksport wersji 1 na wersję 2 z dawnymi adresami pozycji | danaco-official | tak |
| `prepare-inputs.mjs` | zapis `apps/home-site/inputs/content.json` i `problems.json` (bez nadpisywania plików potoku) | danaco-official | tak |
| `tests/` | testy adaptera i renderu Markdown | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
