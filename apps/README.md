# nexus-ai/apps

## Cel
Programy wdrażane: web (interfejs), api (serwer), worker (prace w tle).

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `workspace-api/` | proces `workspace-api`: API modułu workspace na porcie HTTP i `/metrics` na porcie wewnętrznym | krok `workspace.01` | tak |
| `video-api/` | proces API modułu video | krok video.01 | tak |
| `audio-api/` | proces API modułu audio | krok audio.01 | tak |
| `studio-api/` | proces API modułu studio | krok studio.01 | tak |
| `agent-worker/` | proces `agent-worker`: pobieranie i wykonywanie przebiegów agenta (polecenie `nexus-agent-worker`) | krok `agent-nexus.01` | tak |
| `agent-tool-server/` | proces `agent-tool-server`: serwer narzędzi MCP jednego zadania agenta (polecenie `nexus-agent-tool-server`) | krok `agent-nexus.01` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
