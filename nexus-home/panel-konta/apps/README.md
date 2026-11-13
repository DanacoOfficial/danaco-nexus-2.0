# nexus-home/panel-konta/apps

## Cel
Programy Nexus Home: `home-web`, `home-login`, `home-api`.

## Kto korzysta
Agenci budowy Nexus 2.0 i potok wydań `nexus-releases`.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `home-api/` | serwer BFF (FastAPI), punkty wejścia: serwer HTTP i port wewnętrzny z metrykami | krok „Szkielet repozytorium nexus-home” | tak |
| `home-web/` | interfejs Nexus Home (React, Vite) | krok „Szkielet repozytorium nexus-home” | tak |
| `home-login/` | ekran `/zaloguj` na hoście wystawcy (React, Vite) | krok „Szkielet repozytorium nexus-home” | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
