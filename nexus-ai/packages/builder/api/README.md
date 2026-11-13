# nexus-ai/packages/builder/api

## Cel
Pakiet `nexus-builder-api`: fabryka aplikacji FastAPI modułu builder, punkty zdrowia i metryk, kontrole zależności, problemy HTTP, migracje, magazyn stron (`storage/`).

## Kto korzysta
Procesy `apps/builder-*`, testy integracyjne `tests/integration/builder`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `pyproject.toml` | opis pakietu | danaco-official | tak |
| `src/nexus_builder_api/` | kod pakietu; `storage/` opisuje `packages/builder/README.md` | danaco-official | tak |
| `tests/` | testy jednostkowe pakietu | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
