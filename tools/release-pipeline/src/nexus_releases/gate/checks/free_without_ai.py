# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/gate/checks/free_without_ai.py
# Responsibility:   Implements free_without_ai.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola „Zależności Free bez AI”: zależności i konfiguracja Free bez AI
(`contracts/free-without-ai.json`)."""

from __future__ import annotations

import re
from datetime import UTC, date, datetime
from fnmatch import fnmatchcase
from pathlib import Path
from typing import Any

from ..context import Context
from ..locks import NPM, PYTHON, normalize_python_name, read_lockfile
from ..published import load_published, premium_layer_names
from ..registry import check
from ..result import Outcome
from .dependencies import lockfiles

FIRST_LAYER3_NUMBER = 17
LAST_LAYER3_NUMBER = 25
PORT_BLOCK_SIZE = 10
PORT_BASE = 9200
CONFIG_EXTENSIONS = (".toml", ".yaml", ".yml", ".ini", ".cfg", ".json")
CONFIG_DIRECTORIES = ("config", "deploy")
LIST_FILE = "free-without-ai.json"


def layer3_ports() -> set[int]:
    """Stała wymienia bloki `9200 + 10·n` składników warstwy 3 (n = 17–25, rejestr składników
    platformy)."""
    return {
        PORT_BASE + PORT_BLOCK_SIZE * number + offset
        for number in range(FIRST_LAYER3_NUMBER, LAST_LAYER3_NUMBER + 1)
        for offset in range(PORT_BLOCK_SIZE)
    }


def _forbidden(name: str, patterns: list[str], ecosystem: str) -> str | None:
    normalized = normalize_python_name(name) if ecosystem == PYTHON else name
    for pattern in patterns:
        normalized_pattern = normalize_python_name(pattern) if ecosystem == PYTHON else pattern
        if fnmatchcase(normalized, normalized_pattern):
            return pattern
    return None


def _exceptions(context: Context) -> tuple[list[dict[str, Any]], list[str]]:
    """Wyjątki dotyczące tego repozytorium; bez `until` albo po terminie to błąd."""
    active: list[dict[str, Any]] = []
    notes: list[str] = []
    today = datetime.now(UTC).date()
    for exception in context.free_list.get("exceptions", []):
        if exception.get("repository") != context.repository:
            continue
        label = f"wyjątek dla pakietu {exception.get('package', '?')}"
        if not str(exception.get("reason", "")).strip():
            notes.append(f"{label} bez `reason`")
        deadline = exception.get("until")
        if deadline is None:
            notes.append(f"{label} bez `until`")
        elif date.fromisoformat(str(deadline)) < today:
            notes.append(f"{label} po terminie {deadline}")
        else:
            active.append(exception)
    return active, notes


def _forbidden_packages(context: Context) -> dict[str, list[str]]:
    listing = context.free_list["packages"]
    forbidden = {PYTHON: list(listing["python"]), NPM: list(listing["npm"])}
    if context.published_jsonl is not None and context.published_jsonl.is_file():
        for ecosystem, names in premium_layer_names(
            load_published(context.published_jsonl)
        ).items():
            forbidden[ecosystem] += sorted(names)
    return forbidden


def _lockfile_notes(context: Context) -> tuple[list[str], int]:
    forbidden = _forbidden_packages(context)
    active, notes = _exceptions(context)
    allowed = {normalize_python_name(w["package"]) for w in active}
    checked = 0
    for file in lockfiles(context):
        for package in read_lockfile(file):
            checked += 1
            pattern = _forbidden(package.name, forbidden[package.ecosystem], package.ecosystem)
            if pattern and normalize_python_name(package.name) not in allowed:
                notes.append(
                    f"{context.relative(file)}: pakiet {package.name} {package.version} "
                    f"(wzorzec `{pattern}`) jest zakazany w Free bez AI"
                )
    return notes, checked


def config_files(context: Context) -> list[Path]:
    """Funkcja zwraca `*.env.example` oraz pliki ustawień w katalogu głównym, `config/` i
    `deploy/`."""
    result = []
    for file in context.tracked():
        if file.name == LIST_FILE:
            continue
        path = context.relative(file)
        is_template = path.endswith(".env.example") or file.name == ".env.example"
        is_setting = file.suffix in CONFIG_EXTENSIONS and (
            "/" not in path or path.split("/", 1)[0] in CONFIG_DIRECTORIES
        )
        if (is_template or is_setting) and file.name not in (
            "package.json",
            "package-lock.json",
        ):
            result.append(file)
    return result


def _url_patterns(context: Context) -> tuple[re.Pattern[str], re.Pattern[str], re.Pattern[str]]:
    layer3 = context.free_list["layer3"]
    hosts = "|".join(re.escape(host) for host in layer3["hosts"])
    paths = "|".join(re.escape(prefix) for prefix in layer3["path_prefixes"])
    ports = "|".join(str(port) for port in sorted(layer3_ports()))
    return (
        re.compile(rf"(?<![\w.-])(?:{hosts})\.(?:[a-z0-9-]+\.)*danaco-nexus\.pl", re.IGNORECASE),
        re.compile(rf"(?:{paths})"),
        re.compile(rf"(?<![\d.])(?:127\.0\.0\.1|localhost|0\.0\.0\.0)?:(?:{ports})(?!\d)"),
    )


def _config_notes(context: Context) -> list[str]:
    patterns = list(zip(("adres", "ścieżka", "port"), _url_patterns(context), strict=True))
    notes: list[str] = []
    for file in config_files(context):
        content = file.read_text(encoding="utf-8", errors="replace")
        for kind, pattern in patterns:
            hit = pattern.search(content)
            if hit:
                notes.append(f"{context.relative(file)}: {kind} warstwy 3 `{hit.group(0)}` w Free")
    return notes


@check(6, "Zależności Free bez AI", profiles={"free"})
def free_without_ai(context: Context) -> Outcome:
    if context.layer == "premium":
        return Outcome.skipped("repozytorium warstwy premium")
    notes, checked = _lockfile_notes(context)
    notes += _config_notes(context)
    return Outcome.from_notes(
        "free-without-ai.json",
        notes,
        "",
        packages=checked,
        list_version=context.free_list["version"],
    )

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
