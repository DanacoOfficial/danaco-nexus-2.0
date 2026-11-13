# nexus-ai/apps

## Cel
Programy wdrażane: web (interfejs), api (serwer), worker (prace w tle).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | danaco-official | tak |
| `workspace-api/` | proces `workspace-api`: API modułu workspace na porcie HTTP i `/metrics` na porcie wewnętrznym | danaco-official | tak |
| `video-api/` | proces API modułu video | danaco-official | tak |
| `audio-api/` | proces API modułu audio | danaco-official | tak |
| `studio-api/` | proces API modułu studio | danaco-official | tak |
| `builder-api/`, `builder-hosting/`, `builder-worker/` | procesy modułu builder: API, publikacja stron, prace w tle | danaco-official | tak |


## Sprzątanie
Zawartość zarządzana przez git.
