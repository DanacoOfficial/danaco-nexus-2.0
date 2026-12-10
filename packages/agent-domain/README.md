<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           packages/agent-domain/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->

# packages/agent-domain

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

## Testy
Testy jednostkowe w `tests/` nie wymagają PostgreSQL, Valkey, Qdrant ani sieci: zapytania HTTP obsługuje `httpx.MockTransport`, bazę danych SQLite w katalogu tymczasowym, a indeks wektorowy atrapa. Uruchomienie z katalogu pakietu:
```
uv run --all-packages --frozen pytest
```
Testy integracyjne modułu (procesy, piaskownica, API) leżą w `tests/integration/agent` w korzeniu repozytorium i wymagają usług.

| Katalog | Zakres |
|---|---|
| `tests/research/` | wydobywanie treści stron i PDF, ochrona przed SSRF, pobieranie z przekierowaniami i limitami, wyszukiwanie w sieci, bazy prac naukowych (OpenAlex, Semantic Scholar, arXiv, Crossref), baza wiedzy |
| `tests/creative/` | tłumaczenie segmentów i dokumentów DOCX, PPTX, PDF, TXT z zachowaniem formatowania, strony użytkownika (ścieżki, limity, wersje, publikacja, rozdział kont, uwagi przed publikacją), obróbka obrazów (tło, gumka, maski), zadania w tle modułów twórczych |
| `tests/engine/` | odpowiedzi Nexusa na polecenia „/” liczone lokalnie (pomoc, tytuł, kontekst, zużycie, stan, zadania, podagenci, podsumowanie konta) |
| `tests/tools/` | narzędzia bazy wiedzy agenta: zapis źródeł i notatek, odczyt kolekcji, zasłanianie znaków wieloznacznych, rozdział kont |
| `tests/test_knowledge.py` | indeks wektorowy dokumentów na Qdrant w pamięci z atrapą osadzeń: podział na fragmenty, zastępowanie wersji pliku, rozdział kont |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
