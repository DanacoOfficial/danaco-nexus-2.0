# nexus-ai/apps

## Cel
Programy wdrażane: web (interfejs), api (serwer), worker (prace w tle).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `workspace-api/` | proces `workspace-api`: API modułu workspace na porcie HTTP i `/metrics` na porcie wewnętrznym | krok `workspace.01` | tak |
| `video-api/` | proces API modułu video | krok video.01 | tak |
| `audio-api/` | proces API modułu audio | krok audio.01 | tak |
| `studio-api/` | proces API modułu studio | krok studio.01 | tak |
| `builder-api/`, `builder-hosting/`, `builder-worker/` | procesy modułu builder: API, publikacja stron, prace w tle | krok builder.01 | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
