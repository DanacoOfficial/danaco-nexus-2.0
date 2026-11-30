<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/panel-konta/migrations

## Cel
Migracje bazy Nexus Home z fazą `expand` / `contract` / `data`.

## Kto korzysta
Agenci budowy Nexus 2.0 i potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `env.py` | środowisko Alembic (połączenie asynchroniczne, rola migratora, schematy `public` i `notifications`) | danaco-official | tak |
| `script.py.mako` | szablon migracji z nagłówkiem fazy | danaco-official | tak |
| `versions/` | wersje migracji (`0001` — model danych z rozdziału „Model danych” architektury panelu konta; `0002` — schemat `notifications`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
