<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# databases/migrations/chat

## Cel
Migracje Alembic bazy PostgreSQL usługi `services/chat-api` w schemacie `app`:
- `0001_event_bus_tables.py` — tabele szyny zdarzeń `event_outbox` i `processed_events`;
- `0002_conversations_and_messages.py` — rozmowy (`chat_conversations`), członkostwo (`chat_members`), wiadomości (`chat_messages`), wiadomości ukryte u jednego członka (`chat_hidden_messages`), kursory odczytu (`chat_read_cursors`), ustawienia (`chat_user_settings`) i blokady (`chat_blocks`).

Tabela wersji Alembic leży w schemacie `app`.

## Wymagania
Alembic i SQLAlchemy z zależności `services/chat-api`; połączenie ze zmiennych środowiska libpq (`PGHOST`, `PGPORT`, `PGUSER`, `PGDATABASE`, `PGPASSFILE` lub `PGPASSWORD`). Schemat `app` musi istnieć przed pierwszą migracją.

## Szybki start
```
alembic -c databases/migrations/chat/alembic.ini upgrade head
alembic -c databases/migrations/chat/alembic.ini downgrade base
```

## Układ
| Ścieżka | Rola |
|---|---|
| `alembic.ini` | konfiguracja; `script_location` wskazuje ten katalog |
| `env.py` | środowisko Alembic, faza `expand` |
| `versions/` | migracje numerowane `NNNN_<opis>.py` |

Test migracji: `services/chat-api/tests/test_migrations.py` (wymaga `initdb` i `pg_ctl`).

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
