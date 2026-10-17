# wydania/budowa

## Cel
Skrypty budowy Nexus 2.0 krok po kroku: kontrola jakości gałęzi kroku, scalenie kroku do `main` repozytorium wewnętrznego `<element>/kod`, przeniesienie stanu elementu do `repozytorium/<element>` (git subtree) i wypchnięcie na GitHub, zabezpieczenie pracy w toku i zestawienie stanu budowy. GitHub służy wyłącznie jako zdalne repozytorium `DanacoGroup/danaco-nexus-2.0`.

## Kto korzysta
Agenci budowy Nexus 2.0, timer `danaco-nexus-build-safeguard.timer` (`zabezpiecz_prace.py`), właściciel (stan budowy).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `kontrola-kroku.sh` | `nexus-releases gate --event pr` w drzewie roboczym kroku; wynik w `materialy/budowa/dzienniki/<krok>/` | budowa Nexus 2.0 | tak |
| `scal-krok.sh` | scalenie gałęzi kroku do `main` w `<element>/kod` po zielonej kontroli jakości całej aplikacji, potem `wyslij-element.sh` | budowa Nexus 2.0 | tak |
| `wyslij-element.sh` | `git subtree` z `<element>/kod` do `repozytorium/<element>` i wypchnięcie `main` repozytorium | budowa Nexus 2.0 | tak |
| `zabezpiecz_prace.py` | commit niezapisanych zmian w drzewach `materialy/budowa/drzewa`, wypchnięcie gałęzi repozytorium, plik postępu kroku | budowa Nexus 2.0 | tak |
| `status_budowy.py` | zestawienie stanu kroków w `materialy/budowa/dzienniki/stan-budowy.md` | budowa Nexus 2.0 | tak |

## Sprzątanie
Zawartość zarządzana przez git. Wyniki skryptów leżą w `materialy/budowa/` poza repozytorium.
