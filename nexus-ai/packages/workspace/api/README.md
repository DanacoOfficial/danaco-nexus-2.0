# nexus-ai/packages/workspace/api

## Cel
Aplikacja HTTP modułu workspace: punkty zdrowia, metryki i błędy `problem+json`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-workspace-api` | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |
| `src/nexus_workspace_api/` | kod pakietu (`app.py`, `health.py`, `metrics.py`, `problems.py`) | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |
| `src/nexus_workspace_api/migrate.py` | polecenie `nexus-workspace-migrate` (rola `nexus_workspace_migrator`) | krok „Baza nexus_workspace” planu workspace | tak |
| `src/nexus_workspace_api/migration_env/` | środowisko i szablon rewizji Alembic | krok „Baza nexus_workspace” planu workspace | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
