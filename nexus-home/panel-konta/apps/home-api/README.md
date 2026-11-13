# nexus-home/panel-konta/apps/home-api

## Cel
Serwer BFF Nexus Home: trasy `/health/*` na porcie 9200, `/metrics` na porcie wewnętrznym 9201, migracje Alembic.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok „Szkielet repozytorium nexus-home” | tak |
| `src/home_api/` | kod serwera | krok „Szkielet repozytorium nexus-home” | tak |
| `tests/` | testy jednostkowe i API; `tests/db/` — migracje, role i ograniczenia na tymczasowym klastrze PostgreSQL 18; `tests/notifications/` — schemat i retencja powiadomień | kroki „Szkielet repozytorium nexus-home”, „Model danych i migracje panelu konta” i „Schemat powiadomień” | tak |
| `alembic.ini` | konfiguracja Alembic wskazująca `migrations/` | krok „Szkielet repozytorium nexus-home” | tak |
| `pyproject.toml` | pakiet `nexus-home-api` | krok „Szkielet repozytorium nexus-home” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
