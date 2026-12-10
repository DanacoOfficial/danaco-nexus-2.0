# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-api/src/nexus_agent_api/modes.py
# Responsibility:   Implements modes.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-10
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Rejestr trybów przebiegu i trasa `GET /modes` z trybami dozwolonymi dla aplikacji."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import APIRouter, Depends, Query

from nexus_agent_api.access import require_access

router = APIRouter(prefix="/modes", tags=["modes"], dependencies=[Depends(require_access)])


@dataclass(frozen=True)
class ModeSpec:
    """Klasa opisuje tryb przebiegu: nazwę i opis dla interfejsu, usługę dostarczającą
    instrukcję, wersję i aplikacje, które mogą go wywołać (pusta krotka oznacza wszystkie
    aplikacje)."""

    id: str
    name: str
    description: str
    owner: str
    version: str
    callers: tuple[str, ...] = ()

    def allows(self, source_app: str) -> bool:
        """Funkcja zwraca, czy aplikacja ``source_app`` może zlecić przebieg w tym trybie."""
        return not self.callers or source_app in self.callers

    def public(self) -> dict[str, Any]:
        """Funkcja zwraca opis trybu w kształcie odpowiedzi API."""
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "owner": self.owner,
            "version": self.version,
        }


#: Rejestr obejmuje tryby, dla których pakiet `nexus_agent` ma instrukcję (`engine/modes`) albo
#: które działają bez instrukcji dodatkowej (`chat`).
MODES: tuple[ModeSpec, ...] = (
    ModeSpec(
        "chat",
        "Rozmowa",
        "Agent wykonuje polecenie krok po kroku z użyciem dostępnych narzędzi.",
        "nexus-agent",
        "1",
    ),
    ModeSpec(
        "research",
        "Badanie",
        "Agent wyszukuje i porównuje źródła, a wynik zapisuje jako raport z przypisami.",
        "nexus-ai",
        "1",
        ("ai", "agents", "agent"),
    ),
    ModeSpec(
        "code",
        "Kod",
        "Agent pracuje na plikach projektu w piaskownicy z narzędziami programisty.",
        "nexus-workspace",
        "1",
        ("workspace",),
    ),
    ModeSpec(
        "site",
        "Strona",
        "Agent buduje i poprawia stronę internetową w kreatorze.",
        "nexus-builder",
        "1",
        ("builder", "ai"),
    ),
)

_BY_ID = {mode.id: mode for mode in MODES}


def mode_allowed(mode: str, source_app: str) -> bool:
    """Funkcja zwraca, czy tryb istnieje w rejestrze i jest dozwolony dla aplikacji."""
    spec = _BY_ID.get(mode)
    return spec is not None and spec.allows(source_app)


@router.get("")
async def list_modes(
    source_app: str = Query("agent", pattern=r"^[a-z][a-z0-9-]{0,39}$"),
) -> dict[str, Any]:
    """Funkcja zwraca tryby dozwolone dla aplikacji ``source_app``."""
    return {"items": [mode.public() for mode in MODES if mode.allows(source_app)]}


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
