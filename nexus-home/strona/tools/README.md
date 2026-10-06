# nexus-website/tools

## Cel
Narzędzia budowy i kontroli witryny.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `media/manifest.mjs` | budowa i weryfikacja manifestu sum SHA-256 mediów (`buduj`, `sprawdz`) oraz kontrola budżetów R9 (`budzety`) | krok `witryna.08` | tak |
| `build-both.mjs` | budowa obu wariantów i site-urls.json | witryna.02 | tak |
| `screenshots.mjs` | zrzuty ekranów w dwóch szerokościach i motywach | witryna.02 | tak |
| `checks/` | kontrole bramki i kontrola wersji | witryna.02 | tak |
| `content/` | adapter eksportu treści wersji 1 na 2 i przygotowanie wejść budowy | witryna.09 | tak |
| `schema.mjs` | walidator podzbioru JSON Schema dla kontraktów | witryna.10 | tak |
| `downloads.mjs` | wczytanie manifestu pobierania, walidacja i sprawdzanie adresów | witryna.10 | tak |
| `fetch-downloads.mjs` | zapis manifestu do `apps/web/inputs/downloads.json` po walidacji | witryna.10 | tak |
| `check-downloads.mjs` | kontrole `schemat-danych` i `odnosniki-zewnetrzne` dla pobierania | witryna.10 | tak |
| `media/manifest.mjs` | budowa i weryfikacja manifestu sum SHA-256 mediów (`buduj`, `sprawdz`) oraz kontrola budżetów R9 (`budzety`) | witryna.08 | tak |
| `media/publish.mjs`, `media/used.mjs` | kopiowanie użytych plików mediów z katalogu mediów (`NEXUS_MEDIA_DIR` albo `apps/web/inputs/media`) do `apps/web/public/media` z kontrolą sum | witryna.08 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
