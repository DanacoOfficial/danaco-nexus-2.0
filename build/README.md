# nexus-home/build

## Cel
Budowa Nexus 2.0 przez agentów (poza git). Katalog nie jest w git (`.gitignore` repozytorium głównego); opis jest częścią repozytorium.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `chromium/` | źródła Chromium 154 z wynikami budowy i depot_tools (z linii 1 Nexus One) do budowy przeglądarki Nexus One | admin | tak |
| `tools/` | skrypty orkiestracji (szablon, dane planu, przygotowanie wznowienia, stan budowy) i automatycznego wznowienia (`resume-build.sh`, jednostki `danaco-nexus-build-resume`) | admin | tak |
| `notes/` | ustalenia dla kroków czytane przed startem (`wszystkie.md`, `<krok>.md`) | admin | tak |
| `progress/` | postęp kroków po każdym etapie, podstawa kontynuacji po przerwaniu | agenci kroków | tak |
| `state/` | stan każdego kroku planu | potok i agenci Nexus 2.0 | tak |
| `logs/` | dzienniki kroków | potok i agenci Nexus 2.0 | tak |
| `worktrees/` | kopie robocze agentów (git worktree) | potok i agenci Nexus 2.0 | tak |

## Sprzątanie
Sprzątanie według zasad potoku (`architektura-platforma.md`).
