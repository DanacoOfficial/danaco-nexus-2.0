# nexus-home/strona/apps/web

## Cel
Aplikacja witryny w Astro: strony statyczne w dwóch wariantach budowy (produkcja i przedsionek).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `package.json` | zależności i skrypty aplikacji | krok „Potok kontroli jakości witryny” | tak |
| `astro.config.mjs` | konfiguracja budowy; wariant wybiera zmienna SITE_STAGE | krok „Potok kontroli jakości witryny” | tak |
| `src/` | kod stron, układu, danych i stylów | krok „Potok kontroli jakości witryny” | tak |
| `public/` | pliki kopiowane bez zmian: marka, kroje, sprite ikon, motyw | krok „Potok kontroli jakości witryny” | tak |
| `inputs/` | wejścia budowy spoza gita (cennik, rejestr aplikacji, trasy zarezerwowane) | krok „Potok kontroli jakości witryny” | tak |
| `dist/` | wynik budowy: site-production, site-staging, site-urls.json, checks | krok „Potok kontroli jakości witryny” | nie |

## Sprzątanie
Wejścia i wynik budowy są poza gitem (`.gitignore`); `dist/` usuwa się poleceniem rm.
