# nexus-ai/apps

## Cel
Programy wdrażane: web (interfejs), api (serwer), worker (prace w tle).

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | budowa Nexus 2.0 | tak |
| `workspace-api/` | proces `workspace-api`: API modułu workspace na porcie HTTP i `/metrics` na porcie wewnętrznym | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |
| `video-api/` | proces API modułu video | krok „Repozytorium nexus-video z szablonem potoku” planu video | tak |
| `audio-api/` | proces API modułu audio | krok „Repozytorium nexus-audio z szablonem potoku” planu audio | tak |
| `studio-api/` | proces API modułu studio | krok „Repozytorium nexus-ai/kod (moduł packages/studio)” planu studio | tak |
| `builder-api/`, `builder-hosting/`, `builder-worker/` | procesy modułu builder: API, publikacja stron, prace w tle | krok „Repozytorium nexus-builder” planu builder | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
