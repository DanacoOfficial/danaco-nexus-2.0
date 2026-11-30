<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/packages/video/api

## Cel
Aplikacja HTTP modułu video (FastAPI): kontrola stanu `/health/live` i `/health/ready`, ustawienia portu `NEXUS_VIDEO_HTTP_PORT`; trasy `/api/video/v1`.

## Kto korzysta
`apps/video-api`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-video-api` | danaco-official | tak |
| `src/nexus_video_api/` | fabryka aplikacji, kontrola stanu, ustawienia; `migration_env/` — środowisko Alembic i szablon rewizji schematów `media` i `app` | danaco-official | tak |
| `tests/` | testy API i ustawień | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
