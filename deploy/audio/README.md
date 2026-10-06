# nexus-ai/deploy/audio

## Cel
Szablony wdrożenia procesu `audio-api` (jednostka systemd, konfiguracja, `artifact.json`); dodają je kroki wydania planu audio.

## Kto korzysta
Potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok audio.01 | tak |
| `danaco-nexus-audio.service` | jednostka systemd procesu `audio-api` z limitem pamięci z pomiaru (`MemoryMax`) | krok audio.02 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
