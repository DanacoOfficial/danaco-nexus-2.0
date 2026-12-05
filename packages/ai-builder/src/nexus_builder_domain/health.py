# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/ai-builder/src/nexus_builder_domain/health.py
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

CHECK_TIMEOUT_SECONDS = 2.0
LOGGER = logging.getLogger(__name__)

Check = Callable[[], Awaitable[None]]


@dataclass
class HealthRegistry:
    """Nazwane kontrole zależności; kontrola kończy się bez wyjątku, gdy zależność działa."""

    refresh_seconds: float
    checks: dict[str, Check] = field(default_factory=dict)
    failed: set[str] = field(default_factory=set)
    observer: Callable[[str, bool], None] | None = None
    _task: asyncio.Task[None] | None = field(default=None, init=False, repr=False)

    def register(self, name: str, check: Check) -> None:
        self.checks[name] = check
        self.failed.add(name)

    async def _run(self, name: str, check: Check) -> bool:
        try:
            async with asyncio.timeout(CHECK_TIMEOUT_SECONDS):
                await check()
        except Exception as error:  # noqa: BLE001 - każda awaria zależności oznacza brak gotowości
            LOGGER.warning("kontrola %s nieudana: %s", name, type(error).__name__)
            return False
        return True

    async def refresh(self) -> None:
        names = list(self.checks)
        results = await asyncio.gather(*(self._run(n, self.checks[n]) for n in names))
        self.failed = {name for name, ok in zip(names, results, strict=True) if not ok}
        if self.observer is not None:
            for name, ok in zip(names, results, strict=True):
                self.observer(name, ok)

    @property
    def ready(self) -> bool:
        return not self.failed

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
