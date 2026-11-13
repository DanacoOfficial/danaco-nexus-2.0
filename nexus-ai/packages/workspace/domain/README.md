# nexus-ai/packages/workspace/domain

## Cel
Logika modułu workspace niezależna od HTTP: ustawienia procesów i kontrole gotowości.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-workspace-domain` | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |
| `src/nexus_workspace_domain/` | kod pakietu (`settings.py`, `readiness.py`, `checks.py`, `database.py`) | kroki „Repozytorium nexus-ai/kod (moduł packages/workspace)” i „Baza nexus_workspace” planu workspace | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
