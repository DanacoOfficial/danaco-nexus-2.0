# apps/server/pipeline/registry-docs

## Cel
Treści `README.md` katalogów `incoming`, `log` i `keys` rejestru wydań; instalator zapisuje je do `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/<katalog>/README.md`.

## Kto korzysta
`python -m server.install registry --wykonaj`, krok „Katalog rejestru, skrzynka przyjęć, jednostka ścieżki”.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `incoming.md` | opis skrzynki przyjęć | danaco-official | tak |
| `log.md` | opis dzienników rejestru | danaco-official | tak |
| `keys.md` | opis katalogu kluczy publicznych | danaco-official | tak |

## Sprzątanie
Zawartość zarządzana przez git.
