<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           deploy/one/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# deploy/one

## Cel

Przepisy budowy artefaktów elementu Nexus One, niezależne od serwera: serwer Sync, serwer aktualizacji i przeglądarka.
Jednostki systemd, strony Caddy i wartości środowisk nie należą do repozytorium.

## Wymagania

`git`, Node 26 i pnpm 12 (serwer Sync), Go 1.26 (serwer aktualizacji), `depot_tools` i drzewo Chromium poza repozytorium (przeglądarka).

## Szybki start

```bash
deploy/one/build-sync-server.sh   /ścieżka/wyjściowa/sync      # dist/, drizzle/, node_modules produkcyjne, COMMIT
deploy/one/build-update-server.sh /ścieżka/wyjściowa/update    # plik update-server
CHROMIUM_ROOT=... DEPOT_TOOLS_DIR=... deploy/one/build-browser.sh linux_x64_official chrome
```

## Pliki

| Plik | Rola |
|---|---|
| `build-sync-server.sh` | artefakt serwera Sync z czystego klonu zatwierdzonego kodu (wymaga niezmienionego `services/one-sync-server` i `databases/migrations/one`) |
| `build-update-server.sh` | statyczny plik wykonywalny serwera aktualizacji |
| `build-browser.sh` | synchronizacja drzewa Chromium, nałożenie nakładki, budowa wariantu |
| `env.example` | wzór wszystkich zmiennych środowiska elementu (bez wartości sekretnych) |

## Zmienne środowiska

Opis każdej zmiennej: `env.example`.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
