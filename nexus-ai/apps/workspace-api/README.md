<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/apps/workspace-api

## Cel
Proces `workspace-api`: API modułu workspace na porcie HTTP i `/metrics` na porcie wewnętrznym.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `workspace-api` z poleceniem `workspace-api` | danaco-official | tak |
| `src/workspace_api/server.py` | uruchomienie obu portów | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
