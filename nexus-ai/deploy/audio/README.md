<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/deploy/audio

## Cel
Szablony wdrożenia procesu `audio-api` (jednostka systemd, konfiguracja, `artifact.json`); dodają je kroki planu audio; wydaje się całą aplikację `nexus-ai` (rozstrzygnięcie „Wydanie całej aplikacji” z `architektura-nexus.md`).

## Kto korzysta
Platforma (`platforma`) i potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `danaco-nexus-2-audio.service` | jednostka systemd procesu `audio-api` z limitem pamięci z pomiaru (`MemoryMax`) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
