# nexus-home/environments

## Cel
Działające środowiska Nexus 2.0 (poza git). Katalog nie jest w git (`.gitignore` repozytorium głównego); opis jest częścią repozytorium.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `production/` | produkcja | potok i agenci Nexus 2.0 | tak |
| `test/` | środowisko testerów test.danaco-nexus.pl (prawdziwe płatności) | potok i agenci Nexus 2.0 | tak |
| `staging/` | przedsionki aplikacji | potok i agenci Nexus 2.0 | tak |
| `previews/` | podglądy zmian (PR) | potok i agenci Nexus 2.0 | tak |

Każda aplikacja w środowisku ma `<aplikacja>/{app,config,data}`. Dzienniki są poza projektem: `/danaco-services/logs/nexus-home/<środowisko>/` (zasada właściciela 05.10.2026: to, co obsługuje działającą produkcję — Caddy, bazy, programy wspólne, `/etc`, dzienniki — leży poza projektem).

## Sprzątanie
Sprzątanie według zasad potoku (`architektura-platforma.md`).
