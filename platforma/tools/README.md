# platforma/tools

## Cel
Narzędzia kontroli repozytorium uruchamiane z wiersza poleceń i z testów.

## Kto korzysta
Agenci budowy Nexus 2.0, test `tests/test_retired_names.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `check_retired_names.py` | kontrola nazw wycofanych z `contracts/retired-names.txt` (kod 1 przy trafieniu) | krok „Kontrola zgodności dokumentacji i rejestru przed budową (bez zmian na serwerze)” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
