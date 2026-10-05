# nexus-platform/config

## Cel
Dane deklaratywne bez kodu.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `tool-versions.toml` | jedyne źródło wersji Pythona, Node.js, `uv`, `pnpm` i PostgreSQL dla kontroli 1 bramki i szablonu repozytoriów | krok `platforma.W04` | tak |
| `repositories.toml` | rejestr 25 repozytoriów Nexusa: id, nazwa na GitHubie, warstwa, rodzaje, profile bramki, grupa runnerów | krok `platforma.W06` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
