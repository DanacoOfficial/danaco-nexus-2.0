# nexus-home/panel-konta/apps/home-api

## Cel
Serwer BFF Nexus Home: trasy `/health/*` na porcie 9200, `/metrics` na porcie wewnętrznym 9201, migracje Alembic.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `src/home_api/` | kod serwera | danaco-official | tak |
| `tests/` | testy jednostkowe i API; `tests/db/` — migracje, role i ograniczenia na tymczasowym klastrze PostgreSQL 18; `tests/notifications/` — schemat i retencja powiadomień | danaco-official | tak |
| `alembic.ini` | konfiguracja Alembic wskazująca `migrations/` | danaco-official | tak |
| `pyproject.toml` | pakiet `nexus-home-api` | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
