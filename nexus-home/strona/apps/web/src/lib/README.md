# nexus-home/strona/apps/web/src/lib

## Cel
Moduły logiki witryny.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Potok kontroli jakości witryny” | tak |
| `stage.js` | wariant budowy z urls.<stage>.json | krok „Potok kontroli jakości witryny” | tak |
| `urls.js` | adresy stron i wezwań do Nexus Home | krok „Potok kontroli jakości witryny” | tak |
| `products.js` | dostęp do treści produktów i obszarów | krok „Potok kontroli jakości witryny” | tak |
| `seo.js` | dane strukturalne i tytuły | krok „Potok kontroli jakości witryny” | tak |
| `channels.js` | mapa witryny i robots.txt | krok „Potok kontroli jakości witryny” | tak |
| `content-markdown.js` | Markdown treści pomocy na bezpieczny HTML (marked, sanitize-html) | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `content.js` | eksport treści `version: 2`: pozycje, adresy, kategorie pomocy, daty | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `problems.js` | typy problemów z tekstami pomocy dla stron /problemy/<typ> | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `feeds.js` | kanały Atom i RSS bloga ze stabilnymi identyfikatorami | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `search-index.js` | indeks wyszukiwarki z eksportu treści | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `markdown.js` | render treści dokumentów prawnych (akapity, listy, tabele) na HTML | krok „Strona kontaktu i dokumenty prawne” | tak |
| `legal.js` | dostęp do `legal-content.json` i mapy dokumentów prawnych | krok „Strona kontaktu i dokumenty prawne” | tak |
| `media.js` | adresy i lista plików mediów filmów (wideo, plakat, napisy) | krok „Strony usług Premium” | tak |
| `downloads.js` | manifest pobierania aplikacji: wczytanie, kolejność platform, rozmiary plików | krok „Strona pobierania aplikacji” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
