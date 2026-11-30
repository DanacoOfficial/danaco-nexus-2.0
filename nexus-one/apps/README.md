<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-one/apps

## Cel
Osobno budowane programy Nexus One: przeglądarka, serwer Sync i serwer aktualizacji. Jeden program to jeden katalog.

## Kto korzysta
Autorzy składnika, potok budowy artefaktu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `browser/` | nakładka na Chromium (łatki, kod `//nexus`, skrypty budowy, testy E2E) | danaco-official | tak |
| `sync-server/` | serwer protokołu Chromium Sync (NestJS), wyłącznie tryb Sync | danaco-official | tak |
| `update-server/` | serwer aktualizacji Omaha 4 (Go) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
