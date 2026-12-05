# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Środowisko podprocesu bez konfiguracji usługi, ale z ustawieniami pomiaru pokrycia."""

import os


def minimal_process_environment() -> dict[str, str]:
    keep = ("PATH", "COVERAGE_PROCESS_START", "COVERAGE_RCFILE", "COVERAGE_CORE")
    return {name: os.environ[name] for name in keep if name in os.environ}
