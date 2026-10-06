# nexus-ai/packages/workspace/domain

## Cel
Logika modułu workspace niezależna od HTTP: ustawienia procesów i kontrole gotowości.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-workspace-domain` | krok `workspace.01` | tak |
| `src/nexus_workspace_domain/` | kod pakietu (`settings.py`, `readiness.py`, `checks.py`) | krok `workspace.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
