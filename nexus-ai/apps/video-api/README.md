# nexus-ai/apps/video-api

## Cel
Proces API modułu video (`video-api`): uruchamia aplikację z `packages/video/api` na porcie z `NEXUS_VIDEO_HTTP_PORT` (domyślnie 9430).

## Kto korzysta
Jednostka systemd modułu video, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet i polecenie `video-api` | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |
| `src/video_api/main.py` | punkt wejścia procesu | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |
| `tests/` | testy punktu wejścia | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
