# nexus-ai/packages/builder/api

## Cel
Pakiet `nexus-builder-api`: fabryka aplikacji FastAPI modułu builder, punkty zdrowia i metryk, kontrole zależności, problemy HTTP, migracje, magazyn stron (`storage/`).

## Kto korzysta
Procesy `apps/builder-*`, testy integracyjne `tests/integration/builder`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `pyproject.toml` | opis pakietu | krok „Repozytorium nexus-builder” planu builder | tak |
| `src/nexus_builder_api/` | kod pakietu; `storage/` opisuje `packages/builder/README.md` | kroki „Repozytorium nexus-builder” i „Magazyn” planu builder | tak |
| `tests/` | testy jednostkowe pakietu | krok „Repozytorium nexus-builder” planu builder | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
