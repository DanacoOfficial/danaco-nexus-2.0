<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps/services/templates/postgres-ci

## Cel
Szablony jednostek klastra PostgreSQL 18 testowego CI (port 5435) i godzinowego sprzątania jego baz. Symbole `@NAZWA@` wypełnia `python -m services.render jednostki --szablony <ten katalog>` wartościami z `apps/server/values-postgres-ci.env`.

## Kto korzysta
`apps/services/render.py`, `apps/server/ci_cluster*.py`, krok „Klaster PostgreSQL testowy CI”, test `tests/test_ci_cluster_unit.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `danaco-nexus-2-postgres-ci.service.template` | klaster testowy CI (port 5435, gniazdo w `/run/danaco-nexus-sockets/ci`, `fsync=off`, 3G/4G) | danaco-official | tak |
| `danaco-nexus-2-postgres-ci-cleanup.service.template` | jednorazowe uruchomienie `cleanup.sql` kontem klastra | danaco-official | tak |
| `danaco-nexus-2-postgres-ci-cleanup.timer.template` | uruchomienie sprzątania co godzinę | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
