# nexus-ai/packages/builder/domain

## Cel
Pakiet `nexus-builder-domain`: ustawienia, baza, zdrowie, metryki i dziennik modułu builder oraz walidacja i bloby magazynu (`storage/`).

## Kto korzysta
Pakiet `nexus-builder-api`, procesy `apps/builder-*`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `pyproject.toml` | opis pakietu | krok builder.01 | tak |
| `src/nexus_builder_domain/` | kod pakietu | kroki builder.01, builder.03 | tak |
| `tests/` | testy jednostkowe pakietu | kroki builder.01, builder.03 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
