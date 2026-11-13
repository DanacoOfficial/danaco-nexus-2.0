# nexus-ai/tests/workspace/db

## Cel
Testy schematu `workspace` na prawdziwym PostgreSQL: migracje w górę i w dół, ograniczenia, izolacja wierszy (RLS) i uprawnienia ról.

## Kto korzysta
Kontrola jakości kroków `workspace.*`, agenci budowy Nexus 2.0.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `conftest.py` | tymczasowy klaster, role platformy, baza z migracjami | krok „Baza nexus_workspace” planu workspace | tak |
| `test_workspace_migrations.py` | `upgrade head`, `downgrade base`, polecenie `nexus-workspace-migrate` | krok „Baza nexus_workspace” planu workspace | tak |
| `test_workspace_schema.py` | ograniczenia tabel | krok „Baza nexus_workspace” planu workspace | tak |
| `test_workspace_row_level_security.py` | polityki RLS i funkcje zaproszeń | krok „Baza nexus_workspace” planu workspace | tak |
| `test_role_privileges.py` | uprawnienia ról aplikacji i utrzymania, niezmienność `audit_log` | krok „Baza nexus_workspace” planu workspace | tak |

## Sprzątanie
Zawartość zarządzana przez git; klaster testowy w katalogu tymczasowym pytest.
