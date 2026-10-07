# nexus-home/strona/tools/checks/tests

## Cel
Testy kontroli na celowo zepsutych danych (node --test).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | witryna.02 | tak |
| `workspace.mjs` | tymczasowy korzeń z wariantami budowy | witryna.02 | tak |
| `build-checks.test.mjs` | kontrole warunków 9.1 na zbudowanej witrynie | witryna.02 | tak |
| `content-checks.test.mjs` | kontrole treści | witryna.02 | tak |
| `release-check.test.mjs` | progi kontroli wersji | witryna.02 | tak |
| `help-checks.test.mjs` | kontrole stron pomocy i treści (`content-pages`) | witryna.09 | tak |
| `legal.test.mjs` | renderowanie treści prawnej i spójność `legal-content.json` z mapą witryny | witryna.11 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
