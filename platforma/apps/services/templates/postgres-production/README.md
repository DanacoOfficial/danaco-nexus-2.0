<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps/services/templates/postgres-production

## Cel
Szablon jednostki systemd klastra PostgreSQL 18 środowiska `produkcja` Nexusa 2.0 (port 5436, gniazdo w `/run/danaco-nexus-sockets/production`), osobny od klastra przedsionków (`../postgres-staging`). Symbole `@NAZWA@` wypełnia `python -m services.render jednostki --szablony <ten katalog>` wartościami z `apps/server/values-postgres-production.env`.

## Kto korzysta
`apps/services/render.py`, model klastra w `apps/server/database_clusters.py`, test `tests/test_production_cluster_unit.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `danaco-nexus-2-postgres-production.service.template` | klaster PostgreSQL 18 produkcji (konto `nexus-platform`, dane w `environments/production/nexus-home/data/postgres`, limity 6G/8G/512) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
