# nexus-home/build

## Cel
Budowa Nexus 2.0 przez agentów (poza git). Katalog nie jest w git (`.gitignore` repozytorium głównego); opis jest częścią repozytorium.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `state/` | stan każdego kroku planu | potok i agenci Nexus 2.0 | tak |
| `logs/` | dzienniki kroków | potok i agenci Nexus 2.0 | tak |
| `worktrees/` | kopie robocze agentów (git worktree) | potok i agenci Nexus 2.0 | tak |

## Sprzątanie
Sprzątanie według zasad potoku (`architektura-platforma.md`).
