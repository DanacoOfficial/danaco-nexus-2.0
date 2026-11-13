# nexus-home/konta/tests

## Cel
Testy przekrojowe repozytorium: `contract/`, `e2e/`, `integration/`, `vectors/`. Testy jednostkowe leżą przy kodzie w `apps/*` i `packages/*`.

## Kto korzysta
Autorzy składnika, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | szkielet repozytorium (`nexus-releases repository create`) | tak |
| `support/` | tymczasowy klaster PostgreSQL, serwer Valkey i ustawienia testowe | krok „Szkielet repozytorium nexus-identity” | tak |
| `integration/` | kontrole zależności, migracje i procesy uruchomione na prawdziwych usługach | krok „Szkielet repozytorium nexus-identity” | tak |
| `deploy/` | kontrola jednostek systemd | krok „Szkielet repozytorium nexus-identity” | tak |
| `conftest.py` | wspólne fabryki ustawień i aplikacji dla testów | krok „Szkielet repozytorium nexus-identity” | tak |
| `test_*.py` | testy szkieletu: trasy health, metryki, błędy, ustawienia, kontrole, procesy | krok „Szkielet repozytorium nexus-identity” | tak |

## Sprzątanie
Zawartość zarządzana przez git; nowy plik lub katalog dopisuje się do wykazu.
