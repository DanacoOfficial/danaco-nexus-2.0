<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-cloud/tests

## Cel
Testy przekrojowe repozytorium: `contract/`, `e2e/`, `integration/`, `vectors/`. Testy jednostkowe leżą przy kodzie w `apps/*` i `packages/*`.

## Kto korzysta
Autorzy składnika, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `contract/` | testy kontraktowe repozytorium (deklaracja `extensions/premium.json`) | danaco-official | tak |
| `contract/test_internal_surface.py` | port wewnętrzny i `/metrics` poza Caddy, brak tras `healthz`/`readyz` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
