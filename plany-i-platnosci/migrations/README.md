# nexus-billing/migrations

## Cel
Migracje bazy.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
x konfiguracja Alembic; połączenie rolą migratora ze zmiennych `PG*` | krok `platnosci.P01` | tak |
| `alembic.ini` | konfiguracja Alembic; środowisko (`env.py`) leży w `apps/api/src/nexus_billing/alembic_env/`, połączenie rolą migratora ze zmiennych `PG*` | krok `platnosci.P01` | tak |
| `versions/` | rewizje schematu (jeden łańcuch dla całego składnika) | krok `platnosci.P01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
