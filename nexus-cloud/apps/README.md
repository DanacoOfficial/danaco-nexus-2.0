<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-cloud/apps

## Cel
Każdy osobno budowany program repozytorium: interfejs `web`, usługa HTTP `api`, proces roboczy `worker` i inne. Jeden program to jeden katalog z własnym `package.json` albo `pyproject.toml`.

## Kto korzysta
Autorzy składnika, potok budowy artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `api/` | usługa API Nexus Cloud | danaco-official | tak |
| `web/` | moduł interfejsu Nexus Cloud | danaco-official | tak |
| `nextcloud/` | instancja Nextcloud składnika | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
