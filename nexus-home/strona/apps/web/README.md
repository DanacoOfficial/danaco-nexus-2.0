# nexus-home/strona/apps/web

## Cel
Aplikacja witryny w Astro: strony statyczne w dwóch wariantach budowy (produkcja i przedsionek).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json` | zależności i skrypty aplikacji | witryna.02 | tak |
| `astro.config.mjs` | konfiguracja budowy; wariant wybiera zmienna SITE_STAGE | witryna.02 | tak |
| `src/` | kod stron, układu, danych i stylów | witryna.02 | tak |
| `public/` | pliki kopiowane bez zmian: marka, kroje, sprite ikon, motyw | witryna.02 | tak |
| `inputs/` | wejścia budowy spoza gita (cennik, rejestr aplikacji, trasy zarezerwowane) | witryna.02 | tak |
| `dist/` | wynik budowy: site-production, site-staging, site-urls.json, checks | witryna.02 | nie |

## Sprzątanie
Wejścia i wynik budowy są poza gitem (`.gitignore`); `dist/` usuwa się poleceniem rm.
