# nexus-home/strona/tools/content

## Cel
Przygotowanie treści centrum pomocy do budowy witryny: przejście z dzisiejszego eksportu portalu (`wersja: 1`) na kontrakt `version: 2` i zapis wejść budowy.

## Kto korzysta
Budowa witryny (`pnpm run build`, `build:both`), potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `adapter.mjs` | eksport wersji 1 na wersję 2 z dawnymi adresami pozycji | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `prepare-inputs.mjs` | zapis `apps/web/inputs/content.json` i `problems.json` (bez nadpisywania plików potoku) | krok „Pomoc, wiedza, blog i strony treści” | tak |
| `tests/` | testy adaptera i renderu Markdown | krok „Pomoc, wiedza, blog i strony treści” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
