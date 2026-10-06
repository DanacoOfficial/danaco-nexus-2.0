# nexus-home-app/apps

## Cel
Programy Nexus Home: `home-web`, `home-login`, `home-api`.

## Kto korzysta
Agenci orkiestracji Nexus 2.0 i potok `nexus-platform`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `home-api/` | serwer BFF (FastAPI), punkty wejścia: serwer HTTP i port wewnętrzny z metrykami | krok `home.01` | tak |
| `home-web/` | interfejs Nexus Home (React, Vite) | krok `home.01` | tak |
| `home-login/` | ekran `/zaloguj` na hoście wystawcy (React, Vite) | krok `home.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
