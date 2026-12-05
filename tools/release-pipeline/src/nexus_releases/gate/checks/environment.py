# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/environment.py
# Responsibility:   Implements environment.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Wzór środowiska”: każda zmienna środowiska czytana przez kod ma wpis w `*.env.example`."""

from __future__ import annotations

import json
import re

from ..context import Context
from ..registry import check
from ..result import Outcome

READS = (
    re.compile(r"""os\.environ\[\s*["']([A-Z][A-Z0-9_]*)["']\s*\]"""),
    re.compile(r"""os\.environ\.get\(\s*["']([A-Z][A-Z0-9_]*)["']"""),
    re.compile(r"""os\.getenv\(\s*["']([A-Z][A-Z0-9_]*)["']"""),
    re.compile(r"""process\.env\.([A-Z][A-Z0-9_]*)"""),
    re.compile(r"""process\.env\[\s*["']([A-Z][A-Z0-9_]*)["']\s*\]"""),
)
TEMPLATE_ENTRY = re.compile(r"^\s*(?:#\s*)?(?:export\s+)?([A-Z][A-Z0-9_]*)\s*=", re.MULTILINE)
CODE_EXTENSIONS = (".py", ".ts", ".tsx", ".js", ".mjs", ".mts")
SYSTEM_VARIABLES = frozenset(
    {
        "HOME",
        "PATH",
        "PWD",
        "USER",
        "LANG",
        "TMPDIR",
        "TZ",
        "HOSTNAME",
        "NODE_ENV",
        "CREDENTIALS_DIRECTORY",
    }
)
MANIFEST = "environment.json"


def _is_test_file(path: str) -> bool:
    name = path.rsplit("/", 1)[-1]
    return (
        path.startswith(("tests/", "test/"))
        or "/tests/" in path
        or "/__tests__/" in path
        or name.startswith(("test_", "conftest"))
        or ".test." in name
        or ".spec." in name
    )


def variables_from_code(context: Context) -> dict[str, str]:
    """Zmienna -> pierwszy plik, który ją czyta (pliki testowe pomijane)."""
    variables: dict[str, str] = {}
    for file in context.tracked():
        path = context.relative(file)
        if file.suffix not in CODE_EXTENSIONS or _is_test_file(path):
            continue
        content = file.read_text(encoding="utf-8", errors="replace")
        for pattern in READS:
            for name in pattern.findall(content):
                variables.setdefault(name, path)
    return variables


def variables_from_manifest(context: Context) -> dict[str, str]:
    file = context.directory / MANIFEST
    if not file.is_file():
        return {}
    data = json.loads(file.read_text(encoding="utf-8"))
    names = data.get("variables", []) if isinstance(data, dict) else data
    return {str(name): MANIFEST for name in names}


def template_variables(context: Context) -> set[str]:
    templates = [p for p in context.tracked() if p.name.endswith(".env.example")]
    return {
        n for file in templates for n in TEMPLATE_ENTRY.findall(file.read_text(encoding="utf-8"))
    }


@check(31, "Wzór środowiska", kinds={"service"})
def environment_template(context: Context) -> Outcome:
    read_by_code = variables_from_code(context) | variables_from_manifest(context)
    described = template_variables(context) | SYSTEM_VARIABLES
    missing = sorted(set(read_by_code) - described)
    notes = [
        f"{name} (czytana w {read_by_code[name]}) bez wpisu w *.env.example" for name in missing
    ]
    return Outcome.from_notes("env.example", notes, "", variables=len(read_by_code))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
