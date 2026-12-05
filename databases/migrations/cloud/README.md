<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# databases/migrations/cloud

## Cel
Migracje Alembic bazy PostgreSQL usługi `services/cloud-api`: tabele wychodzących i przetworzonych zdarzeń (`event_outbox`, `processed_events`) w schemacie `app`. Tabela wersji Alembic leży w schemacie `app`.

## Wymagania
Alembic i SQLAlchemy z zależności `services/cloud-api`; połączenie ze zmiennych środowiska libpq (`PGHOST`, `PGPORT`, `PGUSER`, `PGDATABASE`, `PGPASSFILE` lub `PGPASSWORD`).

## Szybki start
```
alembic -c databases/migrations/cloud/alembic.ini upgrade head
alembic -c databases/migrations/cloud/alembic.ini downgrade base
```

## Układ
| Ścieżka | Rola |
|---|---|
| `alembic.ini` | konfiguracja; `script_location` wskazuje ten katalog |
| `env.py` | środowisko Alembic, faza `expand` |
| `versions/` | migracje numerowane `NNNN_<opis>.py`; `0001_event_bus_tables.py` tworzy tabele magistrali zdarzeń |

Test migracji: `services/cloud-api/tests/test_migrations.py` (wymaga `initdb` i `pg_ctl`).
