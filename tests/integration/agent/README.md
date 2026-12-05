<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- https://github.com/DanacoOfficial | support@danaco-group.pl -->
<!-- -->
<!-- Module:           tests/integration/agent/README.md -->
<!-- Responsibility:   Documents README.md. -->
<!-- Dependencies:     none -->
<!-- Author:           Danaco Official -->
<!-- Version:          1.0.0, 2026-12-05 -->
<!-- License:          see the LICENSE file or https://www.danaco-group.pl -->

# tests/integration/agent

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

<!-- Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved. -->
<!-- Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl -->
<!-- Support: support@danaco-group.pl -->
