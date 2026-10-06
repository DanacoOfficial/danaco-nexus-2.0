"""Wynik pojedynczej kontroli diagnostyki."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass


@dataclass(slots=True)
class Check:
    """Wynik jednej kontroli; ostrzeżenie to wynik poprawny, który wymaga uwagi właściciela."""

    name: str
    ok: bool
    detail: str
    warning: bool = False


def run_program(
    arguments: list[str], timeout: int = 60, env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Uruchamia program kontroli i zbiera jego wyjście."""
    return subprocess.run(  # noqa: S603 - program bez powłoki, argumenty z kodu
        arguments, capture_output=True, text=True, timeout=timeout, check=False, env=env
    )
