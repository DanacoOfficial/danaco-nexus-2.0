<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# wydania

## Cel
Potok wydań Nexus 2.0 (program `nexus-releases`): kontrola jakości `nexus-releases gate`, artefakt i przyjęcie wersji aplikacji do rejestru, szablon szkieletu repozytorium aplikacji oraz zestawienie stanu budowy. Jednostką wydania jest aplikacja.

## Kto korzysta
Konto `danaco-official` i agenci budowy Nexus 2.0 (kontrola jakości), konta potoku na serwerze (`nexus-releases accept`), instalator platformy (`python -m server.install tool`).

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `pyproject.toml` | pakiet `nexus-releases` bez zależności zewnętrznych (koło z `pipeline/nexus_releases`, dane z `config/` i `repository-template/files`), ustawienia ruff | danaco-official | tak |
| `.python-version` | wersja interpretera dla `uv` | danaco-official | tak |
| `config/` | rejestr repozytoriów kontroli jakości i wersje narzędzi | danaco-official | tak |
| `pipeline/` | pakiet `nexus_releases` i jego testy | danaco-official | tak |
| `repository-template/` | szkielet repozytorium aplikacji | danaco-official | tak |
| `budowa/` | zestawienie stanu budowy (`status_budowy.py`); opis `budowa/README.md` | danaco-official | tak |

## Uruchamianie
Testy pakietu uruchamia `pytest` w `/danaco-nexus/danaco-projects/danaco-nexus-2.0/repositories/danaco-nexus-2.0/platforma` (ścieżka `../wydania/pipeline/tests` w jego konfiguracji). Lint: `uvx ruff check . && uvx ruff format --check .` w tym katalogu.

## Sprzątanie
Zawartość zarządzana przez git. Raport `pipeline/gate-report.json` z uruchomień lokalnych jest ignorowany przez git.
