<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/tests/integration

## Cel
Testy integracyjne wymagające prawdziwych usług (tymczasowe PostgreSQL, Valkey i JWKS).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `workspace/` | testy modułu workspace: `conftest.py` zakłada klaster, `test_health.py` sprawdza punkty zdrowia | danaco-official | tak |
| `builder/` | testy integracyjne modułu builder (PostgreSQL, Valkey, JWKS, procesy, magazyn stron) | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
