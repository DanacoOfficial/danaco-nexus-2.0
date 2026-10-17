# nexus-ai/apps/builder-worker

## Cel
Punkt wejścia: proces roboczy modułu builder (zadania w tle); składa aplikację z pakietów `packages/builder/`.

## Kto korzysta
Jednostki systemd modułu builder (`deploy/systemd/`), testy, kontrola jakości.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `pyproject.toml` | pakiet procesu i polecenie startowe | krok builder.01 | tak |
| `src/builder_worker_process/` | uruchomienie procesu | krok builder.01 | tak |
| `tests/` | testy uruchomienia procesu | krok builder.01 | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
