# nexus-ai/deploy/agent

## Cel
Jednostki systemd procesu roboczego modułu agent (`nexus-agent-worker`): produkcja i staging.

## Kto korzysta
Potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `agent-nexus.01` | tak |
| `danaco-nexus-agent-worker.service` | proces roboczy agenta, produkcja (`MemoryMax=40%`, `OOMPolicy=continue`) | krok `agent-nexus.01` | tak |
| `danaco-nexus-agent-worker-staging.service` | proces roboczy agenta, staging (`MemoryMax=20%`) | krok `agent-nexus.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
