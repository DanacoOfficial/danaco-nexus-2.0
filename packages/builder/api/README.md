# nexus-ai/packages/builder/api

## Cel
Pakiet `nexus-builder-api`: fabryka aplikacji FastAPI modułu builder, punkty zdrowia i metryk, kontrole zależności, problemy HTTP, migracje, magazyn stron (`storage/`).

## Kto korzysta
Procesy `apps/builder-*`, testy integracyjne `tests/integration/builder`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `pyproject.toml` | opis pakietu | krok builder.01 | tak |
| `src/nexus_builder_api/` | kod pakietu; `storage/` opisuje `packages/builder/README.md` | kroki builder.01, builder.03 | tak |
| `tests/` | testy jednostkowe pakietu | krok builder.01 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
