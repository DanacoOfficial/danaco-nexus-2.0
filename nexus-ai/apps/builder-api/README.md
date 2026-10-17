# nexus-ai/apps/builder-api

## Cel
Punkt wejścia: proces API modułu builder; składa aplikację z pakietów `packages/builder/`.

## Kto korzysta
Jednostki systemd modułu builder (`deploy/systemd/`), testy, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `pyproject.toml` | pakiet procesu i polecenie startowe | krok builder.01 | tak |
| `src/builder_api_process/` | uruchomienie procesu | krok builder.01 | tak |
| `tests/` | testy uruchomienia procesu | krok builder.01 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
