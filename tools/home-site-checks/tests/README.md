<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tools/home-site-checks/tests/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tools/home-site-checks/tests

## Cel
Testy kontroli na celowo zepsutych danych (node --test).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `workspace.mjs` | tymczasowy korzeń z wariantami budowy | danaco-official | tak |
| `build-checks.test.mjs` | kontrole warunków jakości budowy na zbudowanej witrynie | danaco-official | tak |
| `content-checks.test.mjs` | kontrole treści | danaco-official | tak |
| `release-check.test.mjs` | progi kontroli wersji | danaco-official | tak |
| `help-checks.test.mjs` | kontrole stron pomocy i treści (`content-pages`) | danaco-official | tak |
| `legal.test.mjs` | renderowanie treści prawnej i spójność `legal-content.json` z mapą witryny | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
