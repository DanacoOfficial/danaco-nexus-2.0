<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-cloud/migrations/versions

## Cel
Rewizje Alembic bazy `nexus_cloud`, każda z nagłówkiem fazy.

## Kto korzysta
Polecenie migracji z `nexus-release.toml`, kontrola jakości 20.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `0001_event_bus_tables.py` | tabele `event_outbox` i `processed_events` w schemacie `app` (faza `expand`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik dopisuje się do wykazu.
