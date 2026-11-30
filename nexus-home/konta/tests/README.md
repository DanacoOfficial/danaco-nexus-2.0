<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/konta/tests

## Cel
Testy przekrojowe repozytorium: `contract/`, `e2e/`, `integration/`, `vectors/`. Testy jednostkowe leżą przy kodzie w `apps/*` i `packages/*`.

## Kto korzysta
Autorzy składnika, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `support/` | tymczasowy klaster PostgreSQL, serwer Valkey i ustawienia testowe | danaco-official | tak |
| `integration/` | kontrole zależności, migracje i procesy uruchomione na prawdziwych usługach | danaco-official | tak |
| `deploy/` | kontrola jednostek systemd | danaco-official | tak |
| `conftest.py` | wspólne fabryki ustawień i aplikacji dla testów | danaco-official | tak |
| `test_*.py` | testy szkieletu: trasy health, metryki, błędy, ustawienia, kontrole, procesy | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
