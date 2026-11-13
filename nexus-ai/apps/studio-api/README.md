# nexus-ai/apps/studio-api

## Cel
Proces API modułu studio (`studio-api`): uruchamia aplikację z `packages/studio/api` na porcie z `NEXUS_STUDIO_HTTP_PORT` (domyślnie 9420).

## Kto korzysta
Jednostka systemd modułu studio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet i polecenie `studio-api` | danaco-official | tak |
| `src/studio_api/main.py` | punkt wejścia procesu | danaco-official | tak |
| `tests/` | testy punktu wejścia | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
