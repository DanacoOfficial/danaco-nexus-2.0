# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/repository/template_match.py
# Responsibility:   Implements template_match.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Zgodność pliku z szablonem: plik zawiera wszystko, czego wymaga szablon, i może mieć więcej."""

from __future__ import annotations

import json
import re
import tomllib
from pathlib import PurePosixPath
from typing import Any

STRUCTURED_SUFFIXES = (".toml", ".json", ".yml", ".yaml")
KEY_VALUE = re.compile(r"^([^\s:#][^:]*?):(?:\s+(.*))?$")


def parse_structured(name: str, text: str) -> Any | None:
    """Funkcja zwraca drzewo danych pliku o znanej strukturze albo `None` dla tekstu bez
    struktury."""
    suffix = PurePosixPath(name).suffix
    if suffix == ".toml":
        return tomllib.loads(text)
    if suffix == ".json":
        return json.loads(text)
    if suffix in (".yml", ".yaml"):
        return parse_yaml(text)
    return None


def missing_settings(expected: Any, actual: Any, path: str = "") -> list[str]:
    """Ścieżki ustawień szablonu, których brakuje w `actual` lub mają inną wartość."""
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            return [path or "."]
        found: list[str] = []
        for key, value in expected.items():
            where = f"{path}.{key}" if path else str(key)
            found += missing_settings(value, actual[key], where) if key in actual else [where]
        return found
    if isinstance(expected, list):
        if not isinstance(actual, list):
            return [path or "."]
        return [
            f"{path}[{position}]"
            for position, item in enumerate(expected)
            if not any(not missing_settings(item, candidate) for candidate in actual)
        ]
    return [] if expected == actual and type(expected) is type(actual) else [path or "."]


def structure_gaps(name: str, expected_text: str, actual_text: str) -> list[str] | None:
    """Brakujące ustawienia szablonu; `None`, gdy plik nie ma struktury i wymaga porównania
    dokładnego."""
    try:
        expected = parse_structured(name, expected_text)
        if expected is None:
            return None
        return missing_settings(expected, parse_structured(name, actual_text))
    except (ValueError, tomllib.TOMLDecodeError):
        return [name]


def parse_yaml(text: str) -> Any:
    """Funkcja czyta podzbiór YAML używany w szablonach: mapy, listy i wartości skalarne w układzie
    blokowym."""
    lines = []
    for raw in text.splitlines():
        content = raw.split(" #", 1)[0].rstrip()
        if content.strip() and not content.lstrip().startswith("#"):
            lines.append((len(content) - len(content.lstrip(" ")), content.strip()))
    if not lines:
        return {}
    value, position = _block(lines, 0, lines[0][0])
    if position != len(lines):
        raise ValueError("niespodziewane wcięcie w YAML")
    return value


def _scalar(text: str) -> Any:
    if len(text) >= 2 and text[0] == text[-1] and text[0] in "\"'":
        return text[1:-1]
    return text


def _block(lines: list[tuple[int, str]], position: int, indent: int) -> tuple[Any, int]:
    if lines[position][1].startswith("- ") or lines[position][1] == "-":
        return _sequence(lines, position, indent)
    return _mapping(lines, position, indent)


def _sequence(lines: list[tuple[int, str]], position: int, indent: int) -> tuple[list, int]:
    items: list[Any] = []
    while position < len(lines) and lines[position][0] == indent and lines[position][1][0] == "-":
        rest = lines[position][1][1:].strip()
        if not rest:
            raise ValueError("pusty element listy YAML")
        inner = indent + (len(lines[position][1]) - len(lines[position][1][1:].lstrip()))
        lines[position] = (inner, rest)
        if KEY_VALUE.match(rest):
            item, position = _mapping(lines, position, inner)
        else:
            item, position = _scalar(rest), position + 1
        items.append(item)
    return items, position


def _mapping(lines: list[tuple[int, str]], position: int, indent: int) -> tuple[dict, int]:
    result: dict[str, Any] = {}
    while position < len(lines) and lines[position][0] == indent:
        match = KEY_VALUE.match(lines[position][1])
        if match is None:
            raise ValueError(f"nieobsługiwana składnia YAML: {lines[position][1]}")
        key, value = match.group(1), match.group(2)
        position += 1
        if value:
            result[key] = _scalar(value)
        elif position < len(lines) and lines[position][0] > indent:
            result[key], position = _block(lines, position, lines[position][0])
        else:
            result[key] = None
    return result, position

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
