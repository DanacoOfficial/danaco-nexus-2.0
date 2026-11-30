<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/panel-konta/apps

## Cel
Programy Nexus Home: `home-web`, `home-login`, `home-api`.

## Kto korzysta
Agenci budowy Nexus 2.0 i potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `home-api/` | serwer BFF (FastAPI), punkty wejścia: serwer HTTP i port wewnętrzny z metrykami | danaco-official | tak |
| `home-web/` | interfejs Nexus Home (React, Vite) | danaco-official | tak |
| `home-login/` | ekran `/zaloguj` na hoście wystawcy (React, Vite) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
