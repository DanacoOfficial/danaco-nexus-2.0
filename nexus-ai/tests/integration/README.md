# nexus-ai/tests/integration

## Cel
Testy integracyjne wymagające prawdziwych usług (tymczasowe PostgreSQL, Valkey i JWKS).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `workspace/` | testy modułu workspace: `conftest.py` zakłada klaster, `test_health.py` sprawdza punkty zdrowia | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |
| `builder/` | testy integracyjne modułu builder (PostgreSQL, Valkey, JWKS, procesy, magazyn stron) | krok „Repozytorium nexus-builder” planu builder | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
