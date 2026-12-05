<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           apps/home-site/src/lib/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# apps/home-site/src/lib

## Cel
Moduły logiki witryny.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `stage.js` | wariant budowy z urls.<stage>.json | danaco-official | tak |
| `urls.js` | adresy stron i wezwań do Nexus Home | danaco-official | tak |
| `products.js` | dostęp do treści produktów i obszarów | danaco-official | tak |
| `seo.js` | dane strukturalne i tytuły | danaco-official | tak |
| `channels.js` | mapa witryny i robots.txt | danaco-official | tak |
| `content-markdown.js` | Markdown treści pomocy na bezpieczny HTML (marked, sanitize-html) | danaco-official | tak |
| `content.js` | eksport treści `version: 2`: pozycje, adresy, kategorie pomocy, daty | danaco-official | tak |
| `problems.js` | typy problemów z tekstami pomocy dla stron /problemy/<typ> | danaco-official | tak |
| `feeds.js` | kanały Atom i RSS bloga ze stabilnymi identyfikatorami | danaco-official | tak |
| `search-index.js` | indeks wyszukiwarki z eksportu treści | danaco-official | tak |
| `markdown.js` | render treści dokumentów prawnych (akapity, listy, tabele) na HTML | danaco-official | tak |
| `legal.js` | dostęp do `legal-content.json` i mapy dokumentów prawnych | danaco-official | tak |
| `media.js` | adresy i lista plików mediów filmów (wideo, plakat, napisy) | danaco-official | tak |
| `downloads.js` | manifest pobierania aplikacji: wczytanie, kolejność platform, rozmiary plików | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
