<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/packages/workspace/domain

## Cel
Logika modułu workspace niezależna od HTTP: ustawienia procesów i kontrole gotowości.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-workspace-domain` | danaco-official | tak |
| `src/nexus_workspace_domain/` | kod pakietu (`settings.py`, `readiness.py`, `checks.py`, `database.py`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
