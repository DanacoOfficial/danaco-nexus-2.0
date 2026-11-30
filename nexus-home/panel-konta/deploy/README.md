<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/panel-konta/deploy

## Cel
Szablony jednostek systemd i wpis rejestru składników (renderuje platforma `platforma`).

## Kto korzysta
Agenci budowy Nexus 2.0 i potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `postgres/roles.sql` | role `nexus_home_app`, `nexus_home_migrator` i baza środowiska (powtarzalny skrypt psql) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
