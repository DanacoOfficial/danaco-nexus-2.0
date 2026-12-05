# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/lock.py
# Responsibility:   Implements lock.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Blokada kanału na cały przebieg operacji: przestawienie, próby i cofnięcie."""

from __future__ import annotations

import fcntl
import os
import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from types import TracebackType
from typing import Self

from .errors import LockBusy, UsageError

WAIT_VARIABLE = "DANACO_NEXUS_2_RELEASES_WAIT_S"
DEFAULT_WAIT_S = 900.0
_PROBE_STEP_S = 0.05


def wait_time(environment: Mapping[str, str] | None = None) -> float:
    """Funkcja zwraca limit oczekiwania na blokadę w sekundach, ze zmiennej
    DANACO_NEXUS_2_RELEASES_WAIT_S."""
    value = (os.environ if environment is None else environment).get(WAIT_VARIABLE)
    if value is None or value == "":
        return DEFAULT_WAIT_S
    try:
        seconds = float(value)
    except ValueError:
        raise UsageError(f"{WAIT_VARIABLE} musi być liczbą sekund, jest: {value!r}") from None
    if seconds < 0:
        raise UsageError(f"{WAIT_VARIABLE} nie może być ujemne: {value}")
    return seconds


class Lock:
    """Funkcja zakłada wyłączną blokadę pliku (flock) z ograniczonym czasem oczekiwania."""

    def __init__(self, path: Path, wait_s: float | None = None) -> None:
        self.path = path
        self.wait_s = wait_time() if wait_s is None else wait_s
        self._descriptor: int | None = None

    @property
    def held(self) -> bool:
        return self._descriptor is not None

    def acquire(self) -> None:
        if self.held:
            raise UsageError(f"Blokada {self.path} jest już zajęta przez ten przebieg.")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(self.path, os.O_RDWR | os.O_CREAT, 0o660)
        end = time.monotonic() + self.wait_s
        while True:
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= end:
                    os.close(descriptor)
                    raise LockBusy(
                        f"Blokada {self.path} zajęta dłużej niż {self.wait_s:g} s."
                    ) from None
                time.sleep(_PROBE_STEP_S)
        self._descriptor = descriptor

    def release(self) -> None:
        if self._descriptor is not None:
            os.close(self._descriptor)
            self._descriptor = None

    def __enter__(self) -> Self:
        self.acquire()
        return self

    def __exit__(
        self,
        typ: type[BaseException] | None,
        value: BaseException | None,
        trace: TracebackType | None,
    ) -> None:
        self.release()


@contextmanager
def under_lock(
    path: Path, wait_s: float | None = None, inherited: Lock | None = None
) -> Iterator[Lock]:
    """Zajmuje blokadę albo przejmuje już trzymaną przez wywołującego (cofnięcie automatyczne).

    Druga blokada tego samego pliku z tego samego procesu zakleszczyłaby się na pierwszej,
    dlatego operacja wywołana w trakcie promocji dostaje jej blokadę, zamiast brać własną.
    """
    if inherited is None:
        with Lock(path, wait_s) as own:
            yield own
        return
    if not inherited.held or inherited.path != path:
        raise UsageError(f"Przekazana blokada nie trzyma {path}.")
    yield inherited

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
