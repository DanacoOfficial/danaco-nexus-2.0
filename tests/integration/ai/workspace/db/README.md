<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tests/integration/ai/workspace/db/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->
# tests/integration/ai/workspace/db

## Cel
Testy schematu `workspace` na prawdziwym PostgreSQL: migracje w górę i w dół, ograniczenia, izolacja wierszy (RLS) i uprawnienia ról.

## Kto korzysta
Kontrola jakości kroków `workspace.*`, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `conftest.py` | tymczasowy klaster, role platformy, baza z migracjami | danaco-official | tak |
| `test_workspace_migrations.py` | `upgrade head`, `downgrade base`, polecenie `nexus-workspace-migrate` | danaco-official | tak |
| `test_workspace_schema.py` | ograniczenia tabel | danaco-official | tak |
| `test_workspace_row_level_security.py` | polityki RLS i funkcje zaproszeń | danaco-official | tak |
| `test_role_privileges.py` | uprawnienia ról aplikacji i utrzymania, niezmienność `audit_log` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git; klaster testowy w katalogu tymczasowym pytest.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
