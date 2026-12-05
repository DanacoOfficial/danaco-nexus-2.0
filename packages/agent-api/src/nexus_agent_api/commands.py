# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-api/src/nexus_agent_api/commands.py
# Responsibility:   Implements commands.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Polecenia „/” dostępne w rozmowie z agentem — lista dla menu w polu wiadomości.

Źródło jest jedno: ``nexus.agent.polecenia`` (ta sama lista decyduje w runnerze, co trafia do CLI).
Menu dostaje polecenia dozwolone i te, które Nexus wykonuje sam; zablokowanych nie pokazuje.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from nexus_agent.engine import commands
from nexus_agent.engine.command_catalog import GROUP

from nexus_agent_api.access import require_access

router = APIRouter(
    prefix="/api/polecenia", tags=["polecenia"], dependencies=[Depends(require_access)]
)


@router.get("")
async def command_list(mode: str | None = Query(default=None, max_length=20)) -> dict[str, Any]:
    """Polecenia do menu (z grupami i opisami po polsku); ``tryb`` zawęża do poleceń tego trybu."""
    return {
        "grupy": [{"id": key, "nazwa": name} for key, name in GROUP.items()],
        "polecenia": commands.for_menu(mode),
    }

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
