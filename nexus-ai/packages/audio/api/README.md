<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/packages/audio/api

## Cel
Aplikacja HTTP modułu audio (FastAPI): kontrola stanu `/health/live` i `/health/ready`, ustawienia portu `NEXUS_AUDIO_HTTP_PORT`; trasy `/api/audio/v1`.

## Kto korzysta
`apps/audio-api`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-audio-api` | danaco-official | tak |
| `src/nexus_audio_api/` | fabryka aplikacji, kontrola stanu, ustawienia | danaco-official | tak |
| `src/nexus_audio_api/engines/` | silniki mowy: Piper, Whisper, dostawca Google, silnik w procesie, tekst do mowy | danaco-official | tak |
| `src/nexus_audio_api/doctor.py` | kontrola gotowości silników (`audio-doctor`) | danaco-official | tak |
| `tests/` | testy API i ustawień | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
