<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps

## Cel
Programy platformy: instalator serwera i rejestr składników z rendererami plików serwera.

## Kto korzysta
Właściciel serwera (instalacja jako root), potok wydań (`nexus-platform services …`), agenci budowy Nexus 2.0, testy w `../tests/`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `server/` | instalator serwera: programy, konta, sekrety, ustawienia, bazy, Valkey, Qdrant, szyna zdarzeń, konta potoku i rejestr wydań | danaco-official | tak |
| `services/` | rejestr składników `components.json`, renderery jednostek i plików usług, przestawienie środowisk aplikacji | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
