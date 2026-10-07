# nexus-ai/apps/video-api

## Cel
Proces API modułu video (`video-api`): uruchamia aplikację z `packages/video/api` na porcie z `NEXUS_VIDEO_HTTP_PORT` (domyślnie 9430).

## Kto korzysta
Jednostka systemd modułu video, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet i polecenie `video-api` | krok video.01 | tak |
| `src/video_api/main.py` | punkt wejścia procesu | krok video.01 | tak |
| `tests/` | testy punktu wejścia | krok video.01 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
