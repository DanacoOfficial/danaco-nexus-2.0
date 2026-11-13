# nexus-cloud/migrations

## Cel
Migracje baz danych z nagłówkiem fazy `expand`, `contract` albo `data`.

## Kto korzysta
Kontrola jakości 20, polecenie migracji potoku.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `alembic.ini`, `env.py` | konfiguracja Alembic; połączenie rolą migracyjną ze zmiennych `PG*` | krok „Szkielet usługi” | tak |
| `versions/` | rewizje Alembic z nagłówkiem fazy; `0001_event_bus_tables.py` zakłada `event_outbox` i `processed_events` | krok „Szkielet usługi” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
