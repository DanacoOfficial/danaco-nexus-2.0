# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/agent-domain/src/nexus_agent/diagnostics/check.py
# Responsibility:   Implements check.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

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
    return subprocess.run(
        arguments, capture_output=True, text=True, timeout=timeout, check=False, env=env
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
