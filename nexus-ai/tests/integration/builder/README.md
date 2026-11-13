# nexus-ai/tests/integration/builder

## Cel
Testy integracyjne modułu builder na tymczasowych PostgreSQL, Valkey i JWKS: procesy, zależności, schemat, migracje, magazyn stron.

## Kto korzysta
Pełne testy repozytorium, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `conftest.py` | przygotowanie usług z `tests/support/builder_services.py` | krok „Repozytorium nexus-builder” planu builder | tak |
| `test_*.py` | testy procesów, kontroli zależności, schematu i magazynu | kroki od „Repozytorium nexus-builder” do „Magazyn” planu builder | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
