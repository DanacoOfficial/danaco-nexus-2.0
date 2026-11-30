<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps/services/templates/postgres-staging

## Cel
Szablon jednostki systemd klastra PostgreSQL 18 środowisk `test` i `przedsionek` (port 5434), osobny od klastra produkcji (port 5436, `../postgres-production`). Symbole `@NAZWA@` wypełnia `python -m services.render jednostki --szablony <ten katalog>` wartościami z `apps/server/values-postgres-staging.env`.

## Kto korzysta
`apps/services/render.py`, krok „Klaster PostgreSQL przedsionków 5434 i role per składnik i środowisko (konwencja środowisk)”, test `tests/test_staging_cluster_unit.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `danaco-nexus-2-postgres-staging.service.template` | klaster PostgreSQL 18 przedsionków (port 5434, gniazdo w `/run/danaco-nexus-sockets/staging`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
