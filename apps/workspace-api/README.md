# nexus-ai/apps/workspace-api

## Cel
Proces `workspace-api`: API modułu workspace na porcie HTTP i `/metrics` na porcie wewnętrznym.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `workspace-api` z poleceniem `workspace-api` | krok `workspace.01` | tak |
| `src/workspace_api/server.py` | uruchomienie obu portów | krok `workspace.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
