"""Katalogi tymczasowe, które przebieg kontroli jakości może zostawić w repozytorium."""

from __future__ import annotations

from pathlib import Path

TEMPORARY_PATTERNS = ("tmp.*", ".tmp/klienci-*")


def temporary_in_repository(directory: Path) -> frozenset[str]:
    return frozenset(
        path.relative_to(directory).as_posix()
        for pattern in TEMPORARY_PATTERNS
        for path in directory.glob(pattern)
    )
