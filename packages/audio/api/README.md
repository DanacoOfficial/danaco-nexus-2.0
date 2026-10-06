# nexus-ai/packages/audio/api

## Cel
Aplikacja HTTP modułu audio (FastAPI): kontrola stanu `/health/live` i `/health/ready`, ustawienia portu `NEXUS_AUDIO_HTTP_PORT`; trasy `/api/audio/v1` dodają kolejne kroki planu.

## Kto korzysta
`apps/audio-api`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-audio-api` | krok audio.01 | tak |
| `src/nexus_audio_api/` | fabryka aplikacji, kontrola stanu, ustawienia | krok audio.01 | tak |
| `tests/` | testy API i ustawień | krok audio.01 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
