# nexus-home/strona/tools/checks/tests

## Cel
Testy kontroli na celowo zepsutych danych (node --test).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `workspace.mjs` | tymczasowy korzeń z wariantami budowy | danaco-official | tak |
| `build-checks.test.mjs` | kontrole warunków jakości budowy na zbudowanej witrynie | danaco-official | tak |
| `content-checks.test.mjs` | kontrole treści | danaco-official | tak |
| `release-check.test.mjs` | progi kontroli wersji | danaco-official | tak |
| `help-checks.test.mjs` | kontrole stron pomocy i treści (`content-pages`) | danaco-official | tak |
| `legal.test.mjs` | renderowanie treści prawnej i spójność `legal-content.json` z mapą witryny | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
