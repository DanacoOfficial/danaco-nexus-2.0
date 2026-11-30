<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/plany-i-platnosci/apps

## Cel
Programy wdrażane: web (interfejs), api (serwer), worker (prace w tle).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `api/` | pakiet `nexus_billing`: trzy aplikacje FastAPI (publiczna, wewnętrzna, webhooki), konfiguracja, baza, uwierzytelnianie, idempotencja, kontrole gotowości | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
