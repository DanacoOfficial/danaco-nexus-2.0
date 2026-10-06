# nexus-ai/packages/video/api

## Cel
Aplikacja HTTP modułu video (FastAPI): kontrola stanu `/health/live` i `/health/ready`, ustawienia portu `NEXUS_VIDEO_HTTP_PORT`; trasy `/api/video/v1` dodają kolejne kroki planu.

## Kto korzysta
`apps/video-api`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-video-api` | krok video.01 | tak |
| `src/nexus_video_api/` | fabryka aplikacji, kontrola stanu, ustawienia; `migration_env/` — środowisko Alembic i szablon rewizji schematów `media` i `app` | krok video.01, video.03 | tak |
| `tests/` | testy API i ustawień | krok video.01 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
