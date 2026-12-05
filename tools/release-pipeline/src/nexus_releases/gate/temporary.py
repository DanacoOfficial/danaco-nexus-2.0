# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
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
