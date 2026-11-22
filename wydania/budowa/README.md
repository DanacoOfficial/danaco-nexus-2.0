<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# wydania/budowa

## Cel
Zestawienie stanu budowy Nexus 2.0. Skrypt `status_budowy.py` czyta karty kroków z `/danaco-nexus/danaco-projects/danaco-nexus-2.0/build/workspace/kroki/` i harmonogram z `build/workspace/dane/harmonogram.json`, a wynik zapisuje w `build/workspace/dzienniki/stan-budowy.md`.

Zabezpieczenie pracy w toku (commit i wypchnięcie gałęzi drzew roboczych w `build/workspace/drzewa/`) wykonuje skrypt `/usr/local/sbin/danaco-nexus-build-safeguard`, uruchamiany przez `danaco-nexus-build-safeguard.timer`; jego źródłem jest repozytorium `danaco-config`.

## Kto korzysta
Konto `danaco-official` i agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `status_budowy.py` | zestawienie stanu kroków w `build/workspace/dzienniki/stan-budowy.md` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git. Wynik skryptu leży w `build/workspace/` poza repozytorium.
