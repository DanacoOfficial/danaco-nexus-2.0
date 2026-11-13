# nexus-ai/packages/video/api

## Cel
Aplikacja HTTP modułu video (FastAPI): kontrola stanu `/health/live` i `/health/ready`, ustawienia portu `NEXUS_VIDEO_HTTP_PORT`; trasy `/api/video/v1` dodają kolejne kroki planu.

## Kto korzysta
`apps/video-api`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-video-api` | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |
| `src/nexus_video_api/` | fabryka aplikacji, kontrola stanu, ustawienia; `migration_env/` — środowisko Alembic i szablon rewizji schematów `media` i `app` | kroki „Repozytorium nexus-video z szablonem potoku” i „Schemat media” planu video | tak |
| `tests/` | testy API i ustawień | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
