# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/analysis.py
# Responsibility:   Implements analysis.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Analiza statyczna bezpieczeństwa”: analiza statyczna bezpieczeństwa (semgrep)."""

from __future__ import annotations

import os

from ..context import Context
from ..registry import check
from ..result import Outcome
from .commands import Command, execute

BASE_CONFIGS = ("p/ci", "p/owasp-top-ten")
LANGUAGE_CONFIGS = {
    "python": "p/python",
    "node": "p/typescript",
    "go": "p/golang",
    "rust": "p/rust",
}
CONFIG_VARIABLE = "DANACO_NEXUS_2_RELEASES_SEMGREP_CONFIGS"


def _semgrep_configs(context: Context) -> list[str]:
    """Rejestr z sieci; `DANACO_NEXUS_2_RELEASES_SEMGREP_CONFIGS` (lista po przecinku) wskazuje reguły lokalne."""
    requested = os.environ.get(CONFIG_VARIABLE)
    if requested:
        return [entry for entry in requested.split(",") if entry]
    language_configs = [
        LANGUAGE_CONFIGS[p] for p in sorted(context.profiles) if p in LANGUAGE_CONFIGS
    ]
    return [*BASE_CONFIGS, *language_configs]


@check(7, "Analiza statyczna bezpieczeństwa")
def semgrep(context: Context) -> Outcome:
    arguments = ["semgrep", "scan", "--severity", "ERROR", "--metrics", "off", "--error"]
    arguments += ["--quiet", "--disable-version-check", "--jobs", "4"]
    for config in _semgrep_configs(context):
        arguments += ["--config", config]
    return execute(context, "semgrep", [Command([*arguments, "."])])

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
