# nexus-home/strona/tools/checks/tests

## Cel
Testy kontroli na celowo zepsutych danych (node --test).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Potok kontroli jakości witryny” | tak |
| `workspace.mjs` | tymczasowy korzeń z wariantami budowy | krok „Potok kontroli jakości witryny” | tak |
| `build-checks.test.mjs` | kontrole warunków jakości budowy na zbudowanej witrynie | krok „Potok kontroli jakości witryny” | tak |
| `content-checks.test.mjs` | kontrole treści | krok „Potok kontroli jakości witryny” | tak |
| `release-check.test.mjs` | progi kontroli wersji | krok „Potok kontroli jakości witryny” | tak |
| `help-checks.test.mjs` | kontrole stron pomocy i treści (`content-pages`) | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `legal.test.mjs` | renderowanie treści prawnej i spójność `legal-content.json` z mapą witryny | krok „Strona kontaktu i dokumenty prawne” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
