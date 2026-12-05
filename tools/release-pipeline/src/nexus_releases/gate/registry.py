# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/registry.py
# Responsibility:   Implements registry.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rejestr kontroli: numer, nazwa, funkcja i warunki uruchomienia."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from .context import EVENTS, Context
from .result import Outcome

CheckFunction = Callable[[Context], Outcome]


@dataclass(frozen=True)
class Check:
    number: int
    name: str
    function: CheckFunction
    profiles: frozenset[str] | None
    kinds: frozenset[str] | None
    events: frozenset[str]

    def skip_reason(self, context: Context) -> str | None:
        if context.event not in self.events:
            return f"kontrola nie dotyczy zdarzenia {context.event}"
        if self.profiles is not None and not (self.profiles & context.profiles):
            return "poza profilami repozytorium"
        if self.kinds is not None and not (self.kinds & context.kinds):
            return "poza rodzajami składnika"
        return None


CHECKS: dict[int, Check] = {}


def check(
    number: int,
    name: str,
    *,
    profiles: Iterable[str] | None = None,
    kinds: Iterable[str] | None = None,
    events: Iterable[str] = EVENTS,
) -> Callable[[CheckFunction], CheckFunction]:
    """Rejestruje funkcję jako kontrolę jakości o danym numerze (platform.md, rozdział „Lista kontroli”)."""

    def decorator(function: CheckFunction) -> CheckFunction:
        if number in CHECKS:
            raise ValueError(f"Kontrola {number} jest już zarejestrowana.")
        CHECKS[number] = Check(
            number,
            name,
            function,
            None if profiles is None else frozenset(profiles),
            None if kinds is None else frozenset(kinds),
            frozenset(events),
        )
        return function

    return decorator

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
