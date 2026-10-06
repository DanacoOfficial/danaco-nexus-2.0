# nexus-ai/packages/agent

## Cel
Moduł `agent` aplikacji Nexus AI: silnik agenta: przebiegi, zadania, piaskownica, narzędzia. Pakiety modułu: `domain/`, `api/`, `ui/`.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | orkiestracja Nexus 2.0 | tak |
| `domain/` | pakiet `nexus-agent-domain` (`nexus_agent`): silnik przebiegu, piaskownica, narzędzia, programy serwera, model danych | krok `agent-nexus.01` | tak |
| `api/` | pakiet `nexus-agent-api` (`nexus_agent_api`): rozmowy, tury, wiadomości, przebiegi i polecenia „/” | krok `agent-nexus.01` | tak |
| `ui/` | pakiety interfejsu modułu (`sse-client`); reszta powstaje w krokach interfejsu | krok `agent-nexus.01` | tak |


## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
