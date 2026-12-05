<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/home-site/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# home-site

## Cel
Witryna produktu Nexus Home (Astro): strony ofert i aplikacji, cennik, pomoc, blog i strony prawne. Treść pochodzi z `src/data/` (produkty, sprzedawca, mapa witryny, treści prawne) oraz z plików wejściowych `inputs/` przygotowywanych przez `tools/home-site-content`. Kontrole treści i zbudowanej witryny leżą w `tools/home-site-checks`.

## Wymagania
Node.js 26, pnpm 12; zależności instaluje `pnpm install` w korzeniu repozytorium. Media witryny leżą poza repozytorium; ich sumy opisuje `media-manifest.json`.

## Szybki start
```sh
pnpm --dir apps/home-site run dev          # serwer deweloperski na 127.0.0.1:4321
pnpm --dir apps/home-site run build        # budowa wariantu produkcyjnego
pnpm --dir apps/home-site run build:both   # warianty produkcyjny i próbny
```

## Testy i kontrole
```sh
pnpm --dir apps/home-site run test             # testy witryny
pnpm --dir tools/home-site-checks run test     # testy kontroli
pnpm --dir apps/home-site run check:content    # kontrole treści (schemat, rejestr, Free bez AI, język, media)
```

## Zmienne środowiska
| Zmienna | Znaczenie |
|---|---|
| `DANACO_NEXUS_2_WEBSITE_INPUTS` | katalog plików wejściowych budowy (domyślnie `inputs/`) |
| `DANACO_NEXUS_2_COOKIE_SECURE` | ustawienie atrybutu `Secure` ciasteczek |
| `HOME_LOGIN_PATH` | ścieżka ekranu logowania |
| `DANACO_NEXUS_2_MEDIA_DIR` | katalog mediów witryny poza repozytorium |

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
