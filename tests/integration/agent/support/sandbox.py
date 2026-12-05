# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/support/sandbox.py
# Responsibility:   Implements sandbox.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wspólne dla testów piaskownicy: wymóg ``bwrap``, pominięcie bez niego i uruchamianie poleceń w
środku."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest
from nexus_agent.sandbox import bwrap, bwrap_runtime

REQUIRED = os.environ.get("DANACO_NEXUS_2_REQUIRE_SANDBOX", "") == "1"

sandbox_mark = pytest.mark.skipif(
    not REQUIRED and not bwrap_runtime.available(), reason="bwrap niedostępny"
)


@pytest.fixture(autouse=True)
def required_sandbox() -> None:
    """Z ``DANACO_NEXUS_2_REQUIRE_SANDBOX=1`` niedziałający ``bwrap`` to błąd, nie pominięcie.

    Błąd w przygotowaniu testu, a nie przy imporcie modułu: błąd zbierania testów przerwałby
    cały przebieg pytest i ukrył wyniki pozostałych plików.
    """
    if REQUIRED and not bwrap_runtime.available():
        pytest.fail(
            "DANACO_NEXUS_2_REQUIRE_SANDBOX=1, a bwrap nie działa na tym serwerze — agent kont klientów "
            "odmawia pracy. Sprawdź pakiet bubblewrap i sysctl "
            "kernel.apparmor_restrict_unprivileged_userns (ma być 0).",
            pytrace=False,
        )


def in_sandbox(command: str, project: Path) -> str:
    """Uruchamia polecenie powłoki w piaskownicy z jednym katalogiem do zapisu."""
    args = bwrap.command(
        bwrap_runtime.find_bwrap(),
        ["/usr/bin/sh", "-c", command],
        cwd=project,
        write=(project,),
    )
    result = subprocess.run(args, capture_output=True, text=True, timeout=60, check=False)
    return result.stdout + result.stderr

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
