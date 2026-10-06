# nexus-ai/packages/agent/domain

## Cel
Pakiet `nexus-agent-domain` (`nexus_agent`): silnik przebiegu agenta, piaskownica, narzędzia, programy serwera i model danych modułu agent.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `agent-nexus.01` | tak |
| `pyproject.toml` | opis pakietu i zależności | krok `agent-nexus.01` | tak |
| `src/nexus_agent/engine/` | silnik przebiegu: uruchomienie `claude -p`, strumień zdarzeń, dopiski, polecenia „/”, tryby, konta CLI | krok `agent-nexus.01` | tak |
| `src/nexus_agent/sandbox/` | piaskownica `bwrap`: montowania, środowisko, sekrety, pośrednik sieci, most MCP, znacznik pochodzenia | krok `agent-nexus.01` | tak |
| `src/nexus_agent/tools/` | narzędzia agenta (rejestr, serwer MCP, programy, środowiska, obrazy, wiedza, strony) | krok `agent-nexus.01` | tak |
| `src/nexus_agent/programs/` | katalog programów serwera i maszyn stref, spis bibliotek | krok `agent-nexus.01` | tak |
| `src/nexus_agent/execution/` | proces roboczy: kolejka zadań, odzyskiwanie, sprzątanie po kredytach | krok `agent-nexus.01` | tak |
| `src/nexus_agent/creative/` | strony użytkownika, tłumaczenie dokumentów, sterownik przeglądarki agenta | krok `agent-nexus.01` | tak |
| `src/nexus_agent/research/` | wyszukiwanie WWW, prace naukowe i baza wiedzy | krok `agent-nexus.01` | tak |
| `src/nexus_agent/ocr/` | rozpoznawanie tekstu w PDF i obrazach | krok `agent-nexus.01` | tak |
| `src/nexus_agent/db/` | model danych i połączenie z bazą | krok `agent-nexus.01` | tak |
| `src/nexus_agent/diagnostics/` | kontrole środowiska agenta (programy, usługi, konta CLI) | krok `agent-nexus.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
