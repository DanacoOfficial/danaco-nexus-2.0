# apps/server/pipeline/registry-docs

## Cel
Treści `README.md` katalogów `incoming`, `log` i `keys` rejestru wydań; instalator zapisuje je do `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/<katalog>/README.md`.

## Kto korzysta
`python -m server.install registry --wykonaj`, krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki”.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `incoming.md` | opis skrzynki przyjęć | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |
| `log.md` | opis dzienników rejestru | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |
| `keys.md` | opis katalogu kluczy publicznych | krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
