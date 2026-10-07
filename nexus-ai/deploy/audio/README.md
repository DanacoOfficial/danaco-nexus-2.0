# nexus-ai/deploy/audio

## Cel
Szablony wdrożenia procesu `audio-api` (jednostka systemd, konfiguracja, `artifact.json`); dodają je kroki planu audio; wydaje się całą aplikację `nexus-ai` (rozstrzygnięcie 29).

## Kto korzysta
Platforma (`repozytorium/platforma`) i potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok audio.01 | tak |
| `danaco-nexus-2-audio.service` | jednostka systemd procesu `audio-api` z limitem pamięci z pomiaru (`MemoryMax`) | krok audio.02 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
