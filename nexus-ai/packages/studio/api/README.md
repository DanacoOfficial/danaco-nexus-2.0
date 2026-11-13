# nexus-ai/packages/studio/api

## Cel
Aplikacja HTTP modułu studio (FastAPI): kontrola stanu `/health/live` i `/health/ready`, ustawienia portu; trasy `/api/studio/v1` dodają kolejne kroki.

## Kto korzysta
`apps/studio-api`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `nexus-studio-api` | krok „Repozytorium nexus-ai/kod (moduł packages/studio)” planu studio | tak |
| `src/nexus_studio_api/` | aplikacja, ustawienia, kontrola stanu; `migration_env/` — środowisko Alembic i szablon rewizji schematu `studio` | kroki „Repozytorium nexus-ai/kod (moduł packages/studio)” i „Schemat studio” planu studio | tak |
| `tests/` | testy API | krok „Repozytorium nexus-ai/kod (moduł packages/studio)” planu studio | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
