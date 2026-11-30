<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
# nexus-ai/packages/studio/api

## Cel
Aplikacja HTTP modułu studio (FastAPI): kontrola stanu `/health/live` i `/health/ready`, ustawienia portu; trasy `/api/studio/v1`.

## Kto korzysta
`apps/studio-api`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-studio-api` | danaco-official | tak |
| `src/nexus_studio_api/` | aplikacja, ustawienia, kontrola stanu; `migration_env/` — środowisko Alembic i szablon rewizji schematu `studio` | danaco-official | tak |
| `tests/` | testy API | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
