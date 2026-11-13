# nexus-ai/tests/integration/builder

## Cel
Testy integracyjne modułu builder na tymczasowych PostgreSQL, Valkey i JWKS: procesy, zależności, schemat, migracje, magazyn stron.

## Kto korzysta
Pełne testy repozytorium, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `conftest.py` | przygotowanie usług z `tests/support/builder_services.py` | danaco-official | tak |
| `test_*.py` | testy procesów, kontroli zależności, schematu i magazynu | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
