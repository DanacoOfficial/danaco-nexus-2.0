# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/accounts-api/src/nexus_identity/health.py
# Responsibility:   Implements health.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole gotowości z wynikiem odświeżanym w tle, bez czekania na zależności w `/health/ready`."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from enum import StrEnum

CHECK_TIMEOUT_SECONDS = 2.0
LOGGER = logging.getLogger(__name__)

Check = Callable[[], Awaitable[None]]


class CheckKind(StrEnum):
    LIGHT = "light"
    HEAVY = "heavy"


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool


@dataclass
class HealthRegistry:
    """Nazwane kontrole zależności; kontrola kończy się bez wyjątku, gdy zależność działa.

    Kontrole lekkie sprawdzają połączenia, ciężkie dodatkowo stan danych; wynik `heavy`
    obejmuje obie grupy.
    """

    refresh_seconds: float
    observer: Callable[[str, bool], None] | None = None
    _checks: dict[str, tuple[CheckKind, Check]] = field(default_factory=dict, init=False)
    _failed: set[str] = field(default_factory=set, init=False)
    _task: asyncio.Task[None] | None = field(default=None, init=False, repr=False)

    def register(self, name: str, check: Check, kind: CheckKind = CheckKind.LIGHT) -> None:
        self._checks[name] = (kind, check)
        self._failed.add(name)

    async def _run(self, name: str, check: Check) -> bool:
        try:
            async with asyncio.timeout(CHECK_TIMEOUT_SECONDS):
                await check()
        except Exception as error:  # noqa: BLE001 - każda awaria zależności oznacza brak gotowości
            LOGGER.warning("kontrola %s nieudana: %s", name, type(error).__name__)
            return False
        return True

    async def refresh(self) -> None:
        names = list(self._checks)
        outcomes = await asyncio.gather(*(self._run(n, self._checks[n][1]) for n in names))
        self._failed = {name for name, ok in zip(names, outcomes, strict=True) if not ok}
        if self.observer is not None:
            for name, ok in zip(names, outcomes, strict=True):
                self.observer(name, ok)

    def report(self, kind: CheckKind) -> list[CheckResult]:
        return [
            CheckResult(name, name not in self._failed)
            for name, (registered, _) in self._checks.items()
            if kind is CheckKind.HEAVY or registered is CheckKind.LIGHT
        ]

    def ready(self, kind: CheckKind) -> bool:
        return all(result.ok for result in self.report(kind))

    async def _loop(self) -> None:
        while True:
            await self.refresh()
            await asyncio.sleep(self.refresh_seconds)

    async def start(self) -> None:
        await self.refresh()
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task
        self._task = None

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
