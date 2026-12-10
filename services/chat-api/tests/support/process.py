# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/chat-api/tests/support/process.py
# Responsibility:   Implements process.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Środowisko podprocesu bez konfiguracji usługi, ale z ustawieniami pomiaru pokrycia."""

import os


def minimal_process_environment() -> dict[str, str]:
    keep = ("PATH", "COVERAGE_PROCESS_START", "COVERAGE_RCFILE", "COVERAGE_CORE")
    return {name: os.environ[name] for name in keep if name in os.environ}


# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
