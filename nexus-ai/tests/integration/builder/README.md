<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/tests/integration/builder

## Cel
Testy integracyjne modułu builder na tymczasowych PostgreSQL, Valkey i JWKS: procesy, zależności, schemat, migracje, magazyn stron.

## Kto korzysta
Pełne testy repozytorium, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `conftest.py` | przygotowanie usług z `tests/support/builder_services.py` | danaco-official | tak |
| `test_*.py` | testy procesów, kontroli zależności, schematu i magazynu | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
