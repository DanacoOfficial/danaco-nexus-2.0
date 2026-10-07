# nexus-ai/apps/audio-api

## Cel
Proces API modułu audio (`audio-api`): uruchamia aplikację z `packages/audio/api` na porcie z `NEXUS_AUDIO_HTTP_PORT` (domyślnie 9440).

## Kto korzysta
Jednostka systemd modułu audio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet i polecenie `audio-api` | krok audio.01 | tak |
| `src/audio_api/main.py` | punkt wejścia procesu | krok audio.01 | tak |
| `src/audio_api/doctor.py` | polecenie `audio-doctor`: kontrola silników mowy i pamięci | krok audio.02 | tak |
| `tests/` | testy punktu wejścia, `audio-doctor` i jednostki systemd | kroki audio.01, audio.02 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
