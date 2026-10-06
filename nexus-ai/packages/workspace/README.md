# nexus-ai/packages/workspace

## Cel
Moduł `workspace` aplikacji Nexus AI: projekty i kod. Pakiety modułu: `domain/`, `api/`, `ui/`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `domain/` | pakiet Pythona `nexus_workspace_domain`: ustawienia (`WORKSPACE_*`), kontrole gotowości | krok `workspace.01` | tak |
| `api/` | pakiet Pythona `nexus_workspace_api`: fabryka aplikacji FastAPI, `/health/live`, `/health/ready`, metryki | krok `workspace.01` | tak |
| `ui/` | pakiet interfejsu (Vite, TypeScript): ścieżki API modułu | krok `workspace.01` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
