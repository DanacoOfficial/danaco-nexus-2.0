"""Polecenia „/” dostępne w rozmowie z agentem — lista dla menu w polu wiadomości.

Źródło jest jedno: ``nexus.agent.polecenia`` (ta sama lista decyduje w runnerze, co trafia do CLI).
Menu dostaje polecenia dozwolone i te, które Nexus wykonuje sam; zablokowanych nie pokazuje.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query

from nexus.agent import polecenia
from nexus.api.auth import require_session

router = APIRouter(prefix="/api/polecenia", tags=["polecenia"], dependencies=[Depends(require_session)])


@router.get("")
async def lista_polecen(tryb: str | None = Query(default=None, max_length=20)) -> dict[str, Any]:
    """Polecenia do menu (z grupami i opisami po polsku); ``tryb`` zawęża do poleceń tego trybu."""
    return {
        "grupy": [{"id": klucz, "nazwa": nazwa} for klucz, nazwa in polecenia.GRUPY.items()],
        "polecenia": polecenia.dla_menu(tryb),
    }
