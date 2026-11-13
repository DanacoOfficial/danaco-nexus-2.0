# nexus-home/strona/tests

## Cel
Testy przekrojowe: contract, e2e, integration, vectors, visual.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `downloads.test.mjs` | testy schematu, zapisu i kontroli adresów pobierania (`node --test tests/`) | krok „Strona pobierania aplikacji” | tak |
| `downloads-page.test.mjs` | testy wczytania manifestu na stronie `/pobierz` | krok „Strona pobierania aplikacji” | tak |
| `media/manifest.test.mjs` | testy manifestu mediów (`node --test tests/media/`) | krok „Strony usług Premium” | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
