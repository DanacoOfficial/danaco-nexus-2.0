# nexus-ai/apps/studio-api

## Cel
Proces API modułu studio (`studio-api`): uruchamia aplikację z `packages/studio/api` na porcie z `NEXUS_STUDIO_HTTP_PORT` (domyślnie 9420).

## Kto korzysta
Jednostka systemd modułu studio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet i polecenie `studio-api` | krok „Repozytorium nexus-ai/kod (moduł packages/studio)” planu studio | tak |
| `src/studio_api/main.py` | punkt wejścia procesu | krok „Repozytorium nexus-ai/kod (moduł packages/studio)” planu studio | tak |
| `tests/` | testy punktu wejścia | krok „Repozytorium nexus-ai/kod (moduł packages/studio)” planu studio | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
