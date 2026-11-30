<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/apps/audio-api

## Cel
Proces API modułu audio (`audio-api`): uruchamia aplikację z `packages/audio/api` na porcie z `NEXUS_AUDIO_HTTP_PORT` (domyślnie 9440).

## Kto korzysta
Jednostka systemd modułu audio, potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet i polecenie `audio-api` | danaco-official | tak |
| `src/audio_api/main.py` | punkt wejścia procesu | danaco-official | tak |
| `src/audio_api/doctor.py` | polecenie `audio-doctor`: kontrola silników mowy i pamięci | danaco-official | tak |
| `tests/` | testy punktu wejścia, `audio-doctor` i jednostki systemd | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
