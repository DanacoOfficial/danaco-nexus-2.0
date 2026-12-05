<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/home-site/inputs/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# apps/home-site/inputs

## Cel
Wejścia budowy pobierane z innych składników; poza gitem.

## Kto korzysta
Kontrole jakości (`tools/checks`) i budowa witryny.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pricing.json` | cennik z artefaktu części `plany-i-platnosci` (opcjonalny do czasu jej wydania) | potok | nie |
| `pricing.source.json` | pochodzenie cennika: component, version, sha256 | potok | nie |
| `reserved-routes.json` | lista tras zarezerwowanych z `contracts/schemas/routes.json` (uzupełnia contracts/expectations) | potok | nie |
| `app-registry.json` | rejestr aplikacji z ekosystemu | potok | nie |
| `content.json` | eksport treści `version: 2` z modułu pomocy (przed jego publikacją: adapter z migawki portalu) | potok albo `tools/home-site-content/prepare-inputs.mjs` | nie |
| `problems.json` | katalog typów problemów z `contracts/schemas/problems.json` | potok albo `tools/home-site-content/prepare-inputs.mjs` | nie |
| `media/` | katalog mediów witryny (film, kampania, ruch, znak) z manifestem sum `deploy/media.json`; publikowany do `public/media` przez `tools/home-site-media/publish.mjs` | danaco-official | nie |

## Sprzątanie
Zawartość zarządzana przez potok; pliki poza gitem.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
