# nexus-ai/packages/workspace

## Cel
Moduł `workspace` aplikacji Nexus AI: projekty i kod. Pakiety modułu: `domain/`, `api/`, `ui/`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `domain/` | pakiet Pythona `nexus_workspace_domain`: ustawienia (`WORKSPACE_*`), kontrole gotowości | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |
| `api/` | pakiet Pythona `nexus_workspace_api`: fabryka aplikacji FastAPI, `/health/live`, `/health/ready`, metryki | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |
| `ui/` | pakiet interfejsu (Vite, TypeScript): ścieżki API modułu | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
