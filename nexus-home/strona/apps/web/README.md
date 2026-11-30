<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/strona/apps/web

## Cel
Aplikacja witryny w Astro: strony statyczne w dwóch wariantach budowy (produkcja i przedsionek).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json` | zależności i skrypty aplikacji | danaco-official | tak |
| `astro.config.mjs` | konfiguracja budowy; wariant wybiera zmienna SITE_STAGE | danaco-official | tak |
| `src/` | kod stron, układu, danych i stylów | danaco-official | tak |
| `public/` | pliki kopiowane bez zmian: marka, kroje, sprite ikon, motyw | danaco-official | tak |
| `inputs/` | wejścia budowy spoza gita (cennik, rejestr aplikacji, trasy zarezerwowane) | danaco-official | tak |
| `dist/` | wynik budowy: site-production, site-staging, site-urls.json, checks | danaco-official | nie |

## Sprzątanie
Wejścia i wynik budowy są poza gitem (`.gitignore`); `dist/` usuwa się poleceniem rm.
