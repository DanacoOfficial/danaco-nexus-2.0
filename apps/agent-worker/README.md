# nexus-ai/apps/agent-worker

## Cel
Proces `agent-worker`: pobiera i wykonuje przebiegi agenta (`nexus-agent-worker`).

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `agent-nexus.01` | tak |
| `pyproject.toml` | opis pakietu i polecenie | krok `agent-nexus.01` | tak |
| `src/agent_worker_process/` | punkt wejścia procesu | krok `agent-nexus.01` | tak |
| `tests/test_agent_worker_main.py` | test punktu wejścia | krok `agent-nexus.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
