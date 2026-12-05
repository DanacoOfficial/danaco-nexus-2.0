<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tests/integration/ai/support/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tests/integration/ai/support

## Cel
Pomocnicze moduły testów integracyjnych: tymczasowy klaster PostgreSQL, serwer Valkey, serwer JWKS i wolne porty.

## Kto korzysta
Testy w `tests/integration/builder` (w tym `builder_schema`), `tests/workspace/db`, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `builder_services.py` | uruchamianie zależności modułu builder na czas testów | danaco-official | tak |
| `builder_schema.py` | role i baza z prawami migratora w testach schematu builder | danaco-official | tak |
| `workspace_schema.py` | role platformy, baza z prawami migratora i praca w imieniu roli w testach schematu workspace | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
