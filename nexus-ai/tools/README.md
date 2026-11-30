<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/tools

## Cel
Skrypty budowy i pakowania.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `build_artifact.py` | budowa artefaktu całej aplikacji (rozstrzygnięcie „Wydanie całej aplikacji” z `architektura-nexus.md`): koła wszystkich pakietów przestrzeni uv i interfejsy wszystkich modułów | danaco-official | tak |
| `test_build_artifact.py` | testy budowy artefaktu i zakresu `[build] include` | danaco-official | tak |


## Sprzątanie
Zawartość zarządzana przez git.
