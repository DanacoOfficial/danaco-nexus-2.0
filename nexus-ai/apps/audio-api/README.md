# nexus-ai/apps/audio-api

## Cel
Proces API modułu audio (`audio-api`): uruchamia aplikację z `packages/audio/api` na porcie z `NEXUS_AUDIO_HTTP_PORT` (domyślnie 9440).

## Kto korzysta
Jednostka systemd modułu audio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet i polecenie `audio-api` | krok „Repozytorium nexus-audio z szablonem potoku” planu audio | tak |
| `src/audio_api/main.py` | punkt wejścia procesu | krok „Repozytorium nexus-audio z szablonem potoku” planu audio | tak |
| `src/audio_api/doctor.py` | polecenie `audio-doctor`: kontrola silników mowy i pamięci | krok „Silniki w procesie” planu audio | tak |
| `tests/` | testy punktu wejścia, `audio-doctor` i jednostki systemd | kroki „Repozytorium nexus-audio z szablonem potoku” i „Silniki w procesie” planu audio | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
