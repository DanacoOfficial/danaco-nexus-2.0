# nexus-ai/tests/integration

## Cel
Testy integracyjne wymagające prawdziwych usług (tymczasowy klaster PostgreSQL).

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `workspace/` | testy modułu workspace: `conftest.py` zakłada klaster, `test_health.py` sprawdza punkty zdrowia | krok `workspace.01` | tak |
| `agent/` | testy modułu agent (atrapa CLI, piaskownica, narzędzia, API) | krok `agent-nexus.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
