# nexus-ai/tests/studio/db

## Cel
Testy migracji i schematu `studio`: `alembic upgrade head`, `downgrade base`, indeksy, ograniczenia CHECK i klucze obce. Fixture w `conftest.py` uruchamia tymczasowy klaster PostgreSQL (`initdb`, `pg_ctl` z PATH) na gnieździe uniksowym i zatrzymuje go po testach.

## Kto korzysta
Moduł studio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `conftest.py` | klaster i baza na test, konfiguracja Alembic | danaco-official | tak |
| `test_studio_schema.py` | testy schematu | danaco-official | tak |

## Sprzątanie
Klaster i bazy są w katalogu tymczasowym pytest i znikają po testach.
