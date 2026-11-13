# nexus-home/strona/tools

## Cel
Narzędzia budowy i kontroli witryny.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `media/manifest.mjs` | budowa i weryfikacja manifestu sum SHA-256 mediów (`buduj`, `sprawdz`) oraz kontrola budżetów rozmiaru mediów (`budzety`) | krok „Strony usług Premium” | tak |
| `build-both.mjs` | budowa obu wariantów i site-urls.json | krok „Potok kontroli jakości witryny” | tak |
| `screenshots.mjs` | zrzuty ekranów w dwóch szerokościach i motywach | krok „Potok kontroli jakości witryny” | tak |
| `checks/` | kontrole jakości i kontrola wersji | krok „Potok kontroli jakości witryny” | tak |
| `content/` | adapter eksportu treści wersji 1 na 2 i przygotowanie wejść budowy | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `schema.mjs` | walidator podzbioru JSON Schema dla kontraktów | krok „Strona pobierania aplikacji” | tak |
| `downloads.mjs` | wczytanie manifestu pobierania, walidacja i sprawdzanie adresów | krok „Strona pobierania aplikacji” | tak |
| `fetch-downloads.mjs` | zapis manifestu do `apps/web/inputs/downloads.json` po walidacji | krok „Strona pobierania aplikacji” | tak |
| `check-downloads.mjs` | kontrole `schemat-danych` i `odnosniki-zewnetrzne` dla pobierania | krok „Strona pobierania aplikacji” | tak |
| `media/publish.mjs`, `media/used.mjs` | kopiowanie użytych plików mediów z katalogu mediów (`NEXUS_MEDIA_DIR` albo `apps/web/inputs/media`) do `apps/web/public/media` z kontrolą sum | krok „Strony usług Premium” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
