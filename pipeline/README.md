# nexus-home/pipeline

## Cel
Potok wydań w działaniu (poza git). Katalog nie jest w git (`.gitignore` repozytorium głównego); opis jest częścią repozytorium.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `runs/` | przebiegi potoku | potok i agenci Nexus 2.0 | tak |
| `locks/` | blokady środowisk | potok i agenci Nexus 2.0 | tak |
| `reports/` | raporty testów, audytów i porównań | potok i agenci Nexus 2.0 | tak |

Dzienniki potoku: `/danaco-services/logs/nexus-home/pipeline/` (poza projektem, zasada właściciela 05.10.2026).

## Sprzątanie
Sprzątanie według zasad potoku (`architektura-platforma.md`).
