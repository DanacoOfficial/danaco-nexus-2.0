# nexus-home/panel-konta/apps/home-api

## Cel
Serwer BFF Nexus Home: trasy `/health/*` na porcie 9200, `/metrics` na porcie wewnętrznym 9201, migracje Alembic.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `home.01` | tak |
| `src/home_api/` | kod serwera | krok `home.01` | tak |
| `tests/` | testy jednostkowe i API; `tests/db/` — migracje, role i ograniczenia na tymczasowym klastrze PostgreSQL 18; `tests/notifications/` — schemat i retencja powiadomień | kroki `home.01`, `home.02`, `r07.01` | tak |
| `alembic.ini` | konfiguracja Alembic wskazująca `migrations/` | krok `home.01` | tak |
| `pyproject.toml` | pakiet `nexus-home-api` | krok `home.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
