# nexus-ai/apps/workspace-api

## Cel
Proces `workspace-api`: API modułu workspace na porcie HTTP i `/metrics` na porcie wewnętrznym.

## Kto korzysta
Agenci budowy Nexus 2.0, potok wydań `nexus-releases`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `pyproject.toml` | pakiet `workspace-api` z poleceniem `workspace-api` | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |
| `src/workspace_api/server.py` | uruchomienie obu portów | krok „Repozytorium nexus-ai/kod (moduł packages/workspace)” planu workspace | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
