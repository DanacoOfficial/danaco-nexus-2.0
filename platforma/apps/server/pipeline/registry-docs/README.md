# apps/server/pipeline/registry-docs

## Cel
Treści `README.md` katalogów `incoming`, `log` i `keys` rejestru wydań; instalator zapisuje je do `/danaco-nexus/danaco-projects/danaco-nexus-2.0/environments/pipeline/wydania/<katalog>/README.md`.

## Kto korzysta
`python -m server.install registry --wykonaj`, krok `platforma.E30`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `incoming.md` | opis skrzynki przyjęć | krok `platforma.E30` | tak |
| `log.md` | opis dzienników rejestru | krok `platforma.E30` | tak |
| `keys.md` | opis katalogu kluczy publicznych | krok `platforma.E30` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
