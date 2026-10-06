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
