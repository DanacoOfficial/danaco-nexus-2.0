# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-api/src/nexus_agent_api/routing.py
# Responsibility:   Implements routing.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wykaz routerów modułu agent i wspólny przedrostek ścieżek kontraktu `/api/agent/v1`."""

from fastapi import APIRouter

from nexus_agent_api import commands, conversations, history, modes, run_list, runs

#: Wszystkie trasy agenta leżą pod tym przedrostkiem (`docs/architecture/agent-nexus.md`, 7.1).
API_PREFIX = "/api/agent/v1"

#: Router rozmów zawiera już trasę wysyłki wiadomości (`messages.router`), więc lista jej nie
#: powtarza; trasa historii ma własny router pod tym samym przedrostkiem `/conversations`.
ROUTERS: tuple[APIRouter, ...] = (
    commands.router,
    conversations.router,
    history.router,
    modes.router,
    run_list.router,
    runs.router,
)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
