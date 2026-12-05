# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/python.py
# Responsibility:   Implements python.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrole „Lint Pythona”, „Typy Pythona” i „Martwy kod Pythona”: lint, typy i martwy kod Pythona."""

from __future__ import annotations

import re

from ..context import Context
from ..registry import check
from ..result import Outcome
from ..run import run_command, tool_version
from .commands import Command, execute, tail

MYPY_THRESHOLD = "checks/mypy.threshold"
VULTURE_ALLOWLIST = "vulture_allowlist.py"
VULTURE_CONFIDENCE = "80"
MYPY_ERRORS = re.compile(r"Found (\d+) errors? in")


@check(8, "Lint Pythona", profiles={"python"})
def ruff(context: Context) -> Outcome:
    return execute(context, "ruff", [Command(["ruff", "check", "."])])


def _mypy_threshold(context: Context) -> int | None:
    """Zapadka repozytoriów wydzielonych z Nexus 1.0; nowe repozytoria jej nie mają."""
    file = context.directory / MYPY_THRESHOLD
    return int(file.read_text(encoding="utf-8").strip()) if file.is_file() else None


@check(9, "Typy Pythona", profiles={"python"})
def mypy(context: Context) -> Outcome:
    result = run_command(
        ["mypy", "--strict", "--cache-dir", str(context.work_dir / "mypy"), "."], context.directory
    )
    version = tool_version("mypy", context.directory)
    hit = MYPY_ERRORS.search(result.output)
    errors = int(hit.group(1)) if hit else 0
    if result.code not in (0, 1) or (result.code == 1 and not hit):
        return Outcome.red("mypy", [f"mypy (kod {result.code}): {tail(result.output)}"], version)
    threshold = _mypy_threshold(context)
    if threshold is None:
        notes = [tail(result.output)] if errors else []
        return Outcome.from_notes("mypy", notes, version, errors=errors)
    notes = (
        [f"liczba błędów mypy {errors} przekracza zapisaną {threshold}"]
        if errors > threshold
        else []
    )
    return Outcome.from_notes("mypy", notes, version, errors=errors, threshold=threshold)


def _vulture_paths(context: Context) -> list[str]:
    declared = context.release.get("vulture", {}).get("paths")
    return list(declared) if declared else ["."]


@check(10, "Martwy kod Pythona", profiles={"python"})
def vulture(context: Context) -> Outcome:
    arguments = ["vulture", *_vulture_paths(context)]
    if (context.directory / VULTURE_ALLOWLIST).is_file():
        arguments.append(VULTURE_ALLOWLIST)
    arguments += ["--min-confidence", VULTURE_CONFIDENCE, "--exclude", ".venv,node_modules"]
    return execute(context, "vulture", [Command(arguments)])

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
