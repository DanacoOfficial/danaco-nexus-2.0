# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/run.py
# Responsibility:   Implements run.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Uruchamianie narzędzi kontroli z limitem czasu i sprzątaniem grup procesów."""

from __future__ import annotations

import contextlib
import ctypes
import os
import signal
import subprocess
import time
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

TOOL_MISSING_CODE = 127
TIMEOUT_CODE = 124
KILL_WAIT_S = 5.0
PR_SET_CHILD_SUBREAPER = 36
_LIVE_GROUPS: set[int] = set()


class CommandResult(NamedTuple):
    code: int
    output: str

    @property
    def ok(self) -> bool:
        return self.code == 0


def _kill_group(group: int) -> None:
    """SIGKILL dla grupy i oczekiwanie, aż żaden jej członek nie działa (SIGKILL jest
    asynchroniczny)."""
    try:
        os.killpg(group, signal.SIGKILL)
    except ProcessLookupError:
        return
    deadline = time.monotonic() + KILL_WAIT_S
    while _group_running(group) and time.monotonic() < deadline:
        time.sleep(0.01)


def _group_running(group: int) -> bool:
    """Czy w grupie jest proces inny niż zombie; czyta `/proc/<pid>/stat` (pola po nazwie)."""
    for stat in Path("/proc").glob("[0-9]*/stat"):
        try:
            fields = stat.read_text().rsplit(")", 1)[1].split()
        except (OSError, IndexError):
            continue
        if int(fields[2]) == group and fields[0] not in ("Z", "X"):
            return True
    return False


def _children(parent: int) -> set[int]:
    """Funkcja zwraca żyjące procesy potomne `parent` (z `/proc/<pid>/stat`, bez zombie)."""
    found: set[int] = set()
    for stat in Path("/proc").glob("[0-9]*/stat"):
        try:
            fields = stat.read_text().rsplit(")", 1)[1].split()
        except (OSError, IndexError):
            continue
        if int(fields[1]) == parent and fields[0] not in ("Z", "X"):
            found.add(int(stat.parent.name))
    return found


def _set_subreaper(enabled: bool) -> bool:
    """Linux: procesy osierocone w poddrzewie trafiają do procesu kontroli jakości zamiast do init.

    Serwer podglądu uruchamiany przez `pnpm` zakłada własną sesję i przeżywa zabicie grupy,
    gdy `pnpm` już się zakończył; bez przejęcia zostaje na porcie i psuje kolejne przebiegi kontroli
    jakości.
    """
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        return libc.prctl(PR_SET_CHILD_SUBREAPER, int(enabled), 0, 0, 0) == 0
    except (OSError, AttributeError):
        return False


def _kill_adopted(before: set[int]) -> None:
    """Funkcja wysyła SIGKILL do procesów przejętych przez kontrolę jakości (z poddrzewami) i zbiera
    ich status."""
    adopted = _children(os.getpid()) - before
    pending = list(adopted)
    victims: set[int] = set()
    while pending:
        pid = pending.pop()
        if pid not in victims:
            victims.add(pid)
            pending.extend(_children(pid))
    for pid in victims:
        with contextlib.suppress(ProcessLookupError):
            os.kill(pid, signal.SIGKILL)
    for pid in adopted:
        with contextlib.suppress(ChildProcessError):
            os.waitpid(pid, 0)


def run_command(
    command: Sequence[str],
    directory: Path,
    *,
    limit_s: float = 600,
    env: Mapping[str, str] | None = None,
) -> CommandResult:
    """Wykonuje polecenie w nowej grupie procesów; po limicie zabija całą grupę."""
    variables = {**os.environ, **(env or {})}
    try:
        process = subprocess.Popen(  # noqa: S603
            list(command),
            cwd=directory,
            env=variables,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            start_new_session=True,
        )
    except FileNotFoundError:
        return CommandResult(TOOL_MISSING_CODE, f"brak programu: {command[0]}")
    _LIVE_GROUPS.add(process.pid)
    try:
        output, _ = process.communicate(timeout=limit_s)
        return CommandResult(process.returncode, output)
    except subprocess.TimeoutExpired:
        _kill_group(process.pid)
        output, _ = process.communicate()
        return CommandResult(TIMEOUT_CODE, f"przekroczono limit {limit_s:.0f} s\n{output}")
    finally:
        _kill_group(process.pid)
        _LIVE_GROUPS.discard(process.pid)


def terminate_processes() -> int:
    """Zabija grupy procesów pozostawione przez kontrole; zwraca ich liczbę."""
    remaining = list(_LIVE_GROUPS)
    for group in remaining:
        _kill_group(group)
        _LIVE_GROUPS.discard(group)
    return len(remaining)


def tool_version(program: str, directory: Path, argument: str = "--version") -> str:
    """Funkcja zwraca pierwszy wiersz wyjścia `program --version`; gdy programu brak, zwraca pusty
    tekst."""
    result = run_command([program, argument], directory, limit_s=30)
    if not result.ok or not result.output.strip():
        return ""
    return result.output.strip().splitlines()[0]


@contextlib.contextmanager
def in_background(
    command: Sequence[str], directory: Path, *, env: Mapping[str, str] | None = None
) -> Iterator[subprocess.Popen[str]]:
    """Proces pomocniczy (serwer podglądu) w osobnej grupie; po bloku zabijana jest cała grupa
    oraz procesy, które z niej uciekły do własnej sesji (przejęte dzięki
    `PR_SET_CHILD_SUBREAPER`)."""
    before = _children(os.getpid())
    adopting = _set_subreaper(True)
    try:
        process = subprocess.Popen(  # noqa: S603
            list(command),
            cwd=directory,
            env={**os.environ, **(env or {})},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        if adopting:
            _set_subreaper(False)
        raise
    _LIVE_GROUPS.add(process.pid)
    try:
        yield process
    finally:
        _kill_group(process.pid)
        process.wait()
        _LIVE_GROUPS.discard(process.pid)
        if adopting:
            _kill_adopted(before)
            _set_subreaper(False)

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
