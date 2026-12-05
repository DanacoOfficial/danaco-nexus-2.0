# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/ai-workspace-api/src/nexus_workspace_domain/readiness.py
# Responsibility:   Implements readiness.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Gotowość procesu: kontrole zależności z wynikiem w pamięci przez ograniczony czas."""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import dataclass

logger = logging.getLogger(__name__)

Check = Callable[[], Awaitable[bool]]
Observer = Callable[[str, bool], None]


@dataclass(frozen=True)
class ReadinessReport:
    """Nazwy kontroli, które nie przeszły; pusta lista oznacza gotowość."""

    failed: tuple[str, ...]

    @property
    def ready(self) -> bool:
        return not self.failed


class Readiness:
    def __init__(
        self,
        checks: Mapping[str, Check],
        *,
        cache_seconds: float,
        timeout_seconds: float,
        observer: Observer | None = None,
    ) -> None:
        self._checks = dict(checks)
        self._cache_seconds = cache_seconds
        self._timeout_seconds = timeout_seconds
        self._observer = observer
        self._lock = asyncio.Lock()
        self._report: ReadinessReport | None = None
        self._computed_at = 0.0

    async def report(self) -> ReadinessReport:
        cached = self._cached()
        if cached is not None:
            return cached
        async with self._lock:
            cached = self._cached()
            if cached is None:
                cached = await self._compute()
                self._report = cached
                self._computed_at = time.monotonic()
            return cached

    def _cached(self) -> ReadinessReport | None:
        age = time.monotonic() - self._computed_at
        return self._report if age < self._cache_seconds else None

    async def _compute(self) -> ReadinessReport:
        names = list(self._checks)
        outcomes = await asyncio.gather(*(self._run(name) for name in names))
        return ReadinessReport(tuple(n for n, ok in zip(names, outcomes, strict=True) if not ok))

    async def _run(self, name: str) -> bool:
        try:
            ok = await asyncio.wait_for(self._checks[name](), self._timeout_seconds)
        except Exception as error:  # noqa: BLE001 - każda awaria kontroli oznacza brak gotowości
            logger.warning("Kontrola gotowości %s nie przeszła: %s", name, type(error).__name__)
            ok = False
        if self._observer is not None:
            self._observer(name, ok)
        return ok

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
