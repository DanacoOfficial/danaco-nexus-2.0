# nexus-ai/apps/builder-hosting

## Cel
Punkt wejścia: proces publikujący wdrożone strony modułu builder; składa aplikację z pakietów `packages/builder/`.

## Kto korzysta
Jednostki systemd modułu builder (`deploy/systemd/`), testy, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `pyproject.toml` | pakiet procesu i polecenie startowe | krok „Repozytorium nexus-builder” planu builder | tak |
| `src/builder_hosting_process/` | uruchomienie procesu | krok „Repozytorium nexus-builder” planu builder | tak |
| `tests/` | testy uruchomienia procesu | krok „Repozytorium nexus-builder” planu builder | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
