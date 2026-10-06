# nexus-ai/packages/agent/api

## Cel
Pakiet `nexus-agent-api` (`nexus_agent_api`): trasy HTTP rozmów, wiadomości, przebiegów i poleceń „/” modułu agent.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `agent-nexus.01` | tak |
| `pyproject.toml` | opis pakietu i zależności | krok `agent-nexus.01` | tak |
| `src/nexus_agent_api/conversations.py` | lista, tworzenie, historia i usuwanie rozmów | krok `agent-nexus.01` | tak |
| `src/nexus_agent_api/messages.py` | wysyłanie wiadomości, dopiski do trwającej pracy, start zadania | krok `agent-nexus.01` | tak |
| `src/nexus_agent_api/turns.py` | składanie historii w tury do wyświetlenia | krok `agent-nexus.01` | tak |
| `src/nexus_agent_api/runs.py` | przebiegi i ich strumień zdarzeń | krok `agent-nexus.01` | tak |
| `src/nexus_agent_api/commands.py` | lista poleceń „/” dla menu | krok `agent-nexus.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
