# nexus-website/tests

## Cel
Testy przekrojowe: contract, e2e, integration, vectors, visual.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `downloads.test.mjs` | testy schematu, zapisu i kontroli adresów pobierania (`node --test tests/`) | witryna.10 | tak |
| `downloads-page.test.mjs` | testy wczytania manifestu na stronie `/pobierz` | witryna.10 | tak |
| `media/manifest.test.mjs` | testy manifestu mediów (`node --test tests/media/`) | witryna.08 | tak |
| `media/manifest.test.mjs` | testy manifestu mediów (`node --test tests/media/`) | krok `witryna.08` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
