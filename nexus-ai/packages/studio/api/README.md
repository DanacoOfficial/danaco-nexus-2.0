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
