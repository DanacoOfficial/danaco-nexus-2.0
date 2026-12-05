# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/diagnostics/run.py
# Responsibility:   Implements run.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wykonywanie kontroli diagnostyki: wszystkie lekkie, ciężkie albo także zapytanie do modelu."""

from __future__ import annotations

import asyncio
import inspect
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from nexus_agent.config import Settings
from nexus_agent.diagnostics import claude, programs, services
from nexus_agent.diagnostics.check import Check

LIGHT = "light"
HEAVY = "heavy"
ONLINE = "online"


@dataclass(frozen=True, slots=True)
class Probe:
    """Klasa opisuje kontrolę do wykonania: funkcję ``(settings)``, rodzaj i miejsce na liście."""

    function: Callable[[Settings], Any]
    kind: str
    order: int


def builtin_probes(settings: Settings, periodic: bool = False) -> list[Probe]:
    """Kontrole agenta; ``periodic`` ogranicza bazę do samego połączenia."""
    tika_kind = LIGHT if settings.tika_url else HEAVY

    def tika(current: Settings) -> Check:
        if current.tika_url:
            return services.check_http("tika", f"{current.tika_url}/version")
        return services.check_tika_app(current)

    steps: tuple[tuple[int, str, Callable[[Settings], Any]], ...] = (
        (10, LIGHT, lambda s: services.check_database(s, connection_only=periodic)),
        (20, LIGHT, services.check_queue),
        (30, LIGHT, services.check_data_dir),
        (40, LIGHT, lambda s: programs.check_font()),
        (50, LIGHT, lambda s: programs.check_programs()),
        (60, LIGHT, lambda s: programs.check_tool_programs()),
        (70, LIGHT, lambda s: programs.check_server_programs()),
        (130, HEAVY, programs.check_realesrgan),
        (140, LIGHT, services.check_qdrant),
        (150, tika_kind, tika),
        (
            160,
            LIGHT,
            lambda s: services.check_http("languagetool", f"{s.languagetool_url}/v2/languages"),
        ),
        (170, LIGHT, services.check_redis),
        (180, HEAVY, services.check_whisper),
        (210, HEAVY, claude.check_claude_cli),
        (220, HEAVY, lambda s: claude.check_mcp_server()),
        (2000, ONLINE, claude.check_claude_online),
    )
    return [Probe(function, kind, order) for order, kind, function in steps]


def run_checks(settings: Settings, online: bool = False, periodic: bool = False) -> list[Check]:
    """Wykonuje kontrole; jedna, która się wysypie, nie zabiera pozostałych.

    ``online`` dokłada zapytanie do modelu; ``periodic`` zostawia wyłącznie kontrole lekkie.
    """
    allowed = {LIGHT} if periodic else {LIGHT, HEAVY, ONLINE} if online else {LIGHT, HEAVY}
    probes = sorted(
        (probe for probe in builtin_probes(settings, periodic) if probe.kind in allowed),
        key=lambda probe: probe.order,
    )
    results: list[Check] = []
    for probe in probes:
        try:
            outcome = probe.function(settings)
            if inspect.isawaitable(outcome):
                outcome = asyncio.run(outcome)
        except Exception as error:  # noqa: BLE001 - diagnostyka ma dojść do końca
            outcome = Check(
                "kontrola przerwana", False, f"{error.__class__.__name__}: {error}"[:300]
            )
        results.extend(outcome if isinstance(outcome, list) else [outcome])
    return results

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
