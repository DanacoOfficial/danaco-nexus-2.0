# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tests/integration/agent/support/programs.py
# Responsibility:   Implements programs.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl

"""Wspólne dla testów programów serwera: wywołanie narzędzia po nazwie i pominięcie
bez ``bwrap``."""

from __future__ import annotations

import pytest
from nexus_agent.sandbox import bwrap_runtime
from nexus_agent.tools.base import registry

from support.harness import ToolHarness

requires_sandbox = pytest.mark.skipif(
    not bwrap_runtime.available(), reason="Brak działającego bwrap"
)


def call(harness: ToolHarness, name: str, /, **arguments: object):  # type: ignore[no-untyped-def]
    tool = registry.get(name)
    return tool.handler(harness.context(), tool.parse(arguments))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
