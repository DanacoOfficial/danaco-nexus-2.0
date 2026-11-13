# nexus-ai/packages/builder/domain

## Cel
Pakiet `nexus-builder-domain`: ustawienia, baza, zdrowie, metryki i dziennik modułu builder oraz walidacja i bloby magazynu (`storage/`).

## Kto korzysta
Pakiet `nexus-builder-api`, procesy `apps/builder-*`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `pyproject.toml` | opis pakietu | krok „Repozytorium nexus-builder” planu builder | tak |
| `src/nexus_builder_domain/` | kod pakietu | kroki „Repozytorium nexus-builder” i „Magazyn” planu builder | tak |
| `tests/` | testy jednostkowe pakietu | kroki „Repozytorium nexus-builder” i „Magazyn” planu builder | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
