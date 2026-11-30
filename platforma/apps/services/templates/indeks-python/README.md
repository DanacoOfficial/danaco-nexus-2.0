<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# platforma/apps/services/templates/indeks-python

## Cel
Szablon jednostki systemd `danaco-nexus-2-indeks-python`: indeks pakietów Pythona PEP 503 Nexusa 2.0 podawany tylko do odczytu na `127.0.0.1:4874` z katalogu rejestru potoku. Symbole `@NAZWA@` wypełnia `python -m services.render jednostki --szablony <ten katalog>` wartościami z `apps/server/values-indeks-python.env`; wynik z opcją `--bez-naglowka` jest równy zainstalowanej jednostce `/etc/systemd/system/danaco-nexus-2-indeks-python.service`, bez niej zawiera dodatkowo nagłówek o pochodzeniu (`test_index_python_unit.py` porównuje je, gdy plik istnieje).

## Kto korzysta
`apps/services/render.py`, test `tests/test_index_python_unit.py`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `danaco-nexus-2-indeks-python.service.template` | serwer plików `python3 -m http.server` na koncie `nexus-pipeline`, `ReadOnlyPaths` na katalogu indeksu | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
