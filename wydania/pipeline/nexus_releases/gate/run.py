"""Uruchamianie narzędzi kontroli z limitem czasu i sprzątaniem grup procesów."""

from __future__ import annotations

import contextlib
import os
import signal
import subprocess
from collections.abc import Iterator, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

TOOL_MISSING_CODE = 127
TIMEOUT_CODE = 124
_LIVE_GROUPS: set[int] = set()


class CommandResult(NamedTuple):
    code: int
    output: str

    @property
    def ok(self) -> bool:
        return self.code == 0


def _kill_group(group: int) -> None:
    with contextlib.suppress(ProcessLookupError):
        os.killpg(group, signal.SIGKILL)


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
    """Pierwszy wiersz wyjścia `program --version`; pusty, gdy programu brak."""
    result = run_command([program, argument], directory, limit_s=30)
    if not result.ok or not result.output.strip():
        return ""
    return result.output.strip().splitlines()[0]


@contextlib.contextmanager
def in_background(
    command: Sequence[str], directory: Path, *, env: Mapping[str, str] | None = None
) -> Iterator[subprocess.Popen[str]]:
    """Proces pomocniczy (serwer podglądu) w osobnej grupie; po bloku cała grupa jest zabijana."""
    process = subprocess.Popen(  # noqa: S603
        list(command),
        cwd=directory,
        env={**os.environ, **(env or {})},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    _LIVE_GROUPS.add(process.pid)
    try:
        yield process
    finally:
        _kill_group(process.pid)
        process.wait()
        _LIVE_GROUPS.discard(process.pid)
