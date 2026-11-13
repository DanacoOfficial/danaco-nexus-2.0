# nexus-ai/packages/audio/api

## Cel
Aplikacja HTTP modułu audio (FastAPI): kontrola stanu `/health/live` i `/health/ready`, ustawienia portu `NEXUS_AUDIO_HTTP_PORT`; trasy `/api/audio/v1` dodają kolejne kroki planu.

## Kto korzysta
`apps/audio-api`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-audio-api` | krok „Repozytorium nexus-audio z szablonem potoku” planu audio | tak |
| `src/nexus_audio_api/` | fabryka aplikacji, kontrola stanu, ustawienia | krok „Repozytorium nexus-audio z szablonem potoku” planu audio | tak |
| `src/nexus_audio_api/engines/` | silniki mowy: Piper, Whisper, dostawca Google, silnik w procesie, tekst do mowy | krok „Silniki w procesie” planu audio | tak |
| `src/nexus_audio_api/doctor.py` | kontrola gotowości silników (`audio-doctor`) | krok „Silniki w procesie” planu audio | tak |
| `tests/` | testy API i ustawień | krok „Repozytorium nexus-audio z szablonem potoku” planu audio | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
