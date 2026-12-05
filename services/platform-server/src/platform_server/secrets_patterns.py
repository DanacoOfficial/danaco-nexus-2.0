# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           services/platform-server/src/platform_server/secrets_patterns.py
# Responsibility:   Implements secrets_patterns.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Wzorce wartości sekretów z manifestu `deploy/secrets.json` wydania składnika."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .secrets_manifest import KATALOG_SRODOWISKA
from .secrets_write import BladSekretu, SecretValueError

MANIFEST_RELATIVE_PATH = Path("app") / "deploy" / "secrets.json"


def manifest_path(root: Path, environment: str, component: str) -> Path:
    """Manifest leży w bieżącym wydaniu składnika, w katalogu środowiska."""
    return root / KATALOG_SRODOWISKA[environment] / component / MANIFEST_RELATIVE_PATH


def load_patterns(path: Path) -> dict[str, re.Pattern[str]]:
    """Wzorce nazw, które je deklarują; brak manifestu oznacza brak dodatkowych ograniczeń."""
    if not path.is_file():
        return {}
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))["secrets"]
        return {
            entry["name"]: re.compile(entry["pattern"]) for entry in entries if "pattern" in entry
        }
    except (ValueError, KeyError, TypeError, re.error) as error:
        raise BladSekretu(f"{path}: manifest sekretów jest niepoprawny") from error


def check_pattern(name: str, content: str, patterns: dict[str, re.Pattern[str]]) -> None:
    """Odrzuca wartość niezgodną ze wzorcem; komunikat nie cytuje wartości."""
    pattern = patterns.get(name)
    if pattern is not None and not pattern.fullmatch(content.removesuffix("\n")):
        raise SecretValueError(f"{name}: wartość niezgodna ze wzorcem z manifestu składnika")

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
