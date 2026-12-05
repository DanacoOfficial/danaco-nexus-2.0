# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           packages/events-python/src/nexus_events/contract_scan.py
# Responsibility:   Implements contract_scan.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Odczyt publikacji i grup konsumentów z kodu Pythona składnika (drzewo AST, bez uruchamiania
kodu)."""

import ast
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

EXCLUDED_DIRECTORIES = {".git", ".venv", "node_modules", "__pycache__", "tests", "migrations"}


@dataclass(frozen=True)
class Publication:
    event_type: str
    source: str | None
    location: str


@dataclass(frozen=True)
class ConsumerGroup:
    group: str
    location: str


def _string(node: ast.expr | None) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _called_name(call: ast.Call) -> str | None:
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return None


def _python_files(root: Path) -> Iterator[Path]:
    for path in sorted(root.rglob("*.py")):
        if not EXCLUDED_DIRECTORIES.intersection(path.relative_to(root).parts):
            yield path


def scan_directory(root: Path) -> tuple[list[Publication], list[ConsumerGroup], list[str]]:
    """Funkcja zwraca wywołania `build_event(<typ>, source=<źródło>)` i `Consumer(<grupa>, ...)` z
    literałami.

    Trzeci element wyniku to pliki, których nie dało się przeczytać jako Python.
    """
    publications: list[Publication] = []
    groups: list[ConsumerGroup] = []
    unreadable: list[str] = []
    for path in _python_files(root):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except (SyntaxError, UnicodeDecodeError, OSError) as error:
            unreadable.append(f"{path.relative_to(root)}: {error}")
            continue
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            location = f"{path.relative_to(root)}:{node.lineno}"
            name = _called_name(node)
            first = _string(node.args[0])
            if name == "build_event" and first is not None:
                source = next((_string(k.value) for k in node.keywords if k.arg == "source"), None)
                publications.append(Publication(first, source, location))
            elif name == "Consumer" and first is not None:
                groups.append(ConsumerGroup(first, location))
    return publications, groups, unreadable

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
