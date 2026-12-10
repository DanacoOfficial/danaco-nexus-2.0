<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# databases/migrations/agent

## Cel
Migracje Alembic bazy PostgreSQL modułu agent (`packages/agent-domain`, modele `nexus_agent.db`): rozmowy, wiadomości, przebiegi, zdarzenia, wywołania narzędzi, pliki, akcje oczekujące, ustawienia i zbiory badań. Schemat PostgreSQL powstaje wyłącznie z tych migracji. Proces roboczy i diagnostyka (`Database.create_schema`) sprawdzają, że baza ma rewizję równą ostatniej migracji, i kończą się błędem `SchemaNotMigrated` z poleceniem migracji, gdy rewizja się różni. SQLite (testy i rozwój) dostaje tabele wprost z modeli.

## Wymagania
Alembic i SQLAlchemy z zależności `packages/agent-domain`. Adres bazy podaje `DANACO_NEXUS_2_DATABASE_URL` (na przykład `postgresql+asyncpg://nexus@127.0.0.1:5433/nexus`); bez tej zmiennej połączenie bierze zmienne libpq (`PGHOST`, `PGPORT`, `PGUSER`, `PGDATABASE`, `PGPASSFILE` albo `PGPASSWORD`). Wydanie bez drzewa repozytorium wskazuje ten katalog zmienną `DANACO_NEXUS_2_MIGRATIONS_DIR`.

## Szybki start
```
alembic -c databases/migrations/agent/alembic.ini upgrade head
alembic -c databases/migrations/agent/alembic.ini check
alembic -c databases/migrations/agent/alembic.ini downgrade base
```

## Układ
| Ścieżka | Rola |
|---|---|
| `alembic.ini` | konfiguracja; `script_location` wskazuje `packages/agent-domain/src/nexus_agent/alembic_env` |
| `versions/` | migracje numerowane `NNNN_<opis>.py`; `0001_initial_schema.py` tworzy 12 tabel modułu; `0002_message_idempotency_key.py` dodaje `messages.idempotency_key` z indeksem unikalnym `(conversation_id, idempotency_key)` dla `Idempotency-Key` wysyłki `POST /api/agent/v1/runs` |

Nowa zmiana modelu wymaga nowej migracji (`alembic revision --autogenerate`), wpisu w `databases/migration-checksums.tsv` (`python3 tests/standard/test_migration_checksums.py --write`) i zdanego `alembic check`. Test migracji: `tests/integration/agent/test_migrations.py` (wymaga `initdb`, `pg_ctl` i `psql` z PostgreSQL 18).
