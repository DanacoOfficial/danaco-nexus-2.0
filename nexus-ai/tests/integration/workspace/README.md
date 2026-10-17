# nexus-ai/tests/integration/workspace

## Cel
Testy punktów zdrowia modułu workspace na tymczasowym klastrze PostgreSQL.

## Kto korzysta
Pełne testy repozytorium, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `__init__.py` | rozdziela moduły `conftest` o tej samej nazwie | krok workspace.01 | tak |
| `conftest.py` | tymczasowy klaster i aplikacja | krok workspace.01 | tak |
| `test_health.py` | punkty zdrowia | krok workspace.01 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
