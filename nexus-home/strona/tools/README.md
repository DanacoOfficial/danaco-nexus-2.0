<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-home/strona/tools

## Cel
Narzędzia budowy i kontroli witryny.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `media/manifest.mjs` | budowa i weryfikacja manifestu sum SHA-256 mediów (`buduj`, `sprawdz`) oraz kontrola budżetów rozmiaru mediów (`budzety`) | danaco-official | tak |
| `build-both.mjs` | budowa obu wariantów i site-urls.json | danaco-official | tak |
| `screenshots.mjs` | zrzuty ekranów w dwóch szerokościach i motywach | danaco-official | tak |
| `checks/` | kontrole jakości i kontrola wersji | danaco-official | tak |
| `content/` | adapter eksportu treści wersji 1 na 2 i przygotowanie wejść budowy | danaco-official | tak |
| `schema.mjs` | walidator podzbioru JSON Schema dla kontraktów | danaco-official | tak |
| `downloads.mjs` | wczytanie manifestu pobierania, walidacja i sprawdzanie adresów | danaco-official | tak |
| `fetch-downloads.mjs` | zapis manifestu do `apps/web/inputs/downloads.json` po walidacji | danaco-official | tak |
| `check-downloads.mjs` | kontrole `schemat-danych` i `odnosniki-zewnetrzne` dla pobierania | danaco-official | tak |
| `media/publish.mjs`, `media/used.mjs` | kopiowanie użytych plików mediów z katalogu mediów (`NEXUS_MEDIA_DIR` albo `apps/web/inputs/media`) do `apps/web/public/media` z kontrolą sum | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
