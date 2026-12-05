# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/tools/environment.py
# Responsibility:   Implements environment.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Strefy środowisk: prawdziwy Windows 11, Android 15 i Linux (Debian 13) do budowy i testów
aplikacji.

Maszyny stoją poza Nexusem: usługa ``danaco-srodowiska`` (konto techniczne z dostępem do Dockera
i KVM) trzyma w każdej strefie jeden wzorzec, stałą liczbę gniazd (maszyn) i kolejkę z priorytetami
(produkcja Nexusa przed pracą właściciela i agentów) — każda sesja startuje z czystego obrazu
wzorcowego na własnej warstwie różnicowej, a po końcu sesji warstwa i katalog wymiany znikają.
Program z ``/danaco-nexus/danaco-programs``, który projekt musi przerobić, trafia do maszyny operacją
``przeslij_program`` — katalog programów zostaje tylko do odczytu. Nexus łączy się z usługą
gniazdem uniksowym (``Settings.environments_socket``) z serwera
MCP, który działa poza piaskownicą — piaskownica nie dostaje ani tego gniazda, ani Dockera, ani KVM,
więc kod klienta nie ma drogi do roota serwera.

Tożsamość zadania (konto i rozmowa) bierze się ze zmiennych serwera MCP ustawionych przez runner,
nie z argumentów modelu: zadanie nie może podszyć się pod cudzą sesję. Projekt to katalog sesji
modułu Kod (``DANACO_NEXUS_2_PROJECT_DIRECTORY``) albo projekt konta wskazany nazwą. Projekt idzie do maszyny
archiwum tar bez dowiązań; wyniki wracają do ``wyniki-<strefa>/`` w projekcie po sprawdzeniu
ścieżek.
"""

from __future__ import annotations

from nexus_agent.tools.base import ToolContext, ToolError, ToolResult, registry
from nexus_agent.tools.environment_input import (
    DESCRIPTION,
    WITHOUT_INPUT,
    EnvironmentInput,
    known,
)
from nexus_agent.tools.environment_operations import OPERATIONS


@registry.register("srodowisko", DESCRIPTION, EnvironmentInput)
def srodowisko(ctx: ToolContext, args: EnvironmentInput) -> ToolResult:
    if ctx.guest:
        raise ToolError(
            "Maszyny Windows, Android i Linux są dostępne w planach z subskrypcją, nie na "
            "koncie próbnym."
        )
    op = args.operation
    handler = OPERATIONS.get(op)
    if handler is None:
        raise ToolError(f"Nieznana operacja {op}.")
    if op not in ("wykaz", "instrukcja"):
        if op not in WITHOUT_INPUT and args.zone not in known(ctx.run_id):
            raise ToolError(
                "Najpierw pobierz instrukcję maszyny: "
                f"srodowisko(operacja='instrukcja', strefa='{args.zone}'). "
                "Instrukcję maszyny pobierasz obowiązkowo w zadaniu przed wejściem na nią; "
                "potem ponów operację."
            )
        if op in ("instaluj", "uruchom", "dziennik", "ui") and args.zone != "android":
            raise ToolError(f"Operacja {op} dotyczy strefy android.")
    return handler(ctx, args, {"strefa": args.zone})

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
