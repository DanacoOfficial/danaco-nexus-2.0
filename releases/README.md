# nexus-home/releases

## Cel
Wydania niezmienne (poza git). Katalog nie jest w git (`.gitignore` repozytorium głównego); opis jest częścią repozytorium.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `apps/` | wydania każdej aplikacji: <aplikacja>/<wersja>/ | potok i agenci Nexus 2.0 | tak |
| `ecosystem/` | wydania całości: zamek, rejestr aplikacji, raporty | potok i agenci Nexus 2.0 | tak |
| `channels/` | które wydanie jest na którym środowisku | potok i agenci Nexus 2.0 | tak |

## Sprzątanie
Sprzątanie według zasad potoku (`architektura-platforma.md`).
