# nexus-ai/tests/integration/agent

## Cel
Testy modułu agent: przebieg przez atrapę CLI, piaskownica, narzędzia, programy serwera i API rozmów.

## Kto korzysta
Agenci budowy Nexus 2.0, potok `nexus-platform`, właściciel.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | krok `agent-nexus.01` | tak |
| `conftest.py` | wspólne fikstury i izolacja ustawień | krok `agent-nexus.01` | tak |
| `fake_claude.py` | atrapa Claude Code CLI (`fake_claude_events.py`, `fake_claude_scenarios.py`) | krok `agent-nexus.01` | tak |
| `support/` | wspólne pomocniki: harness narzędzi, aplikacja API, atrapa księgi kredytów, piaskownica | krok `agent-nexus.01` | tak |
| `test_*.py` | testy według obszarów: runner, sandbox, programs, tools, environment, API | krok `agent-nexus.01` | tak |

## Sprzątanie
Zawartość zarządzana przez git i kroki planu.
