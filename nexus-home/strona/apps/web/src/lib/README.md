# nexus-home/strona/apps/web/src/lib

## Cel
Moduły logiki witryny.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | witryna.02 | tak |
| `stage.js` | wariant budowy z urls.<stage>.json | witryna.02 | tak |
| `urls.js` | adresy stron i wezwań do Nexus Home | witryna.02 | tak |
| `products.js` | dostęp do treści produktów i obszarów | witryna.02 | tak |
| `seo.js` | dane strukturalne i tytuły | witryna.02 | tak |
| `channels.js` | mapa witryny i robots.txt | witryna.02 | tak |
| `content-markdown.js` | Markdown treści pomocy na bezpieczny HTML (marked, sanitize-html) | witryna.09 | tak |
| `content.js` | eksport treści `version: 2`: pozycje, adresy, kategorie pomocy, daty | witryna.09 | tak |
| `problems.js` | typy problemów z tekstami pomocy dla stron /problemy/<typ> | witryna.09 | tak |
| `feeds.js` | kanały Atom i RSS bloga ze stabilnymi identyfikatorami | witryna.09 | tak |
| `search-index.js` | indeks wyszukiwarki z eksportu treści | witryna.09 | tak |
| `markdown.js` | render treści dokumentów prawnych (akapity, listy, tabele) na HTML | witryna.11 | tak |
| `legal.js` | dostęp do `legal-content.json` i mapy dokumentów prawnych | witryna.11 | tak |
| `media.js` | adresy i lista plików mediów filmów (wideo, plakat, napisy) | witryna.08 | tak |
| `downloads.js` | manifest pobierania aplikacji: wczytanie, kolejność platform, rozmiary plików | witryna.10 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
