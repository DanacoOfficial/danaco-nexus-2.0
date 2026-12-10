<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/agent-api/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->

# packages/agent-api

## Cel
Pakiet `nexus-agent-api` (`nexus_agent_api`): trasy HTTP rozmów, wiadomości, przebiegów i poleceń „/” modułu agent. Routery mają ścieżki względne (`/commands`, `/conversations`, `/runs`); proces `services/agent-api` montuje je wszystkie z listy `routing.ROUTERS` pod prefiksem `routing.API_PREFIX` = `/api/agent/v1`.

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
| `src/nexus_agent_api/history.py` | historia wypowiedzi rozmowy stronami z kursorem `before_id` i narzędziami przebiegu przy ostatniej odpowiedzi | krok `agent-nexus.02` | tak |
| `src/nexus_agent_api/run_list.py` | lista przebiegów konta z kursorem i filtrami (`GET /runs`) | krok `agent-nexus.02` | tak |
| `src/nexus_agent_api/run_view.py` | pola stanu przebiegu z kontraktu (`start_s`, `credits_charged`, `credit_limit_per_run`) | krok `agent-nexus.02` | tak |
| `src/nexus_agent_api/modes.py` | rejestr trybów przebiegu z aplikacjami wywołującymi i trasa `GET /modes` | krok `agent-nexus.02` | tak |
| `src/nexus_agent_api/routing.py` | prefiks `/api/agent/v1` i lista routerów do zamontowania | krok `agent-nexus.02` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
