# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/release-pipeline/src/nexus_releases/repository/size.py
# Responsibility:   Implements size.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Rozmiar kodu (kontrola jakości „Układ i rozmiar kodu”, załącznik „Układ repozytorium i struktura
kodu (model Vercel / Turborepo)”): pliki, pliki zbiorcze i rozmiar PR."""

from __future__ import annotations

import re
from pathlib import Path, PurePosixPath

from ..errors import UsageError
from ..gate.run import run_command
from .scaffold import ESLINT_FILE
from .template import MANAGED_FILES

MAX_FILE_LINES = 400
MAX_TEST_FILE_LINES = 600
MAX_AGGREGATE_FILE_LINES = 150
MAX_PULL_REQUEST_CODE_LINES = 400
CODE_SUFFIXES = frozenset(
    {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".go", ".rs", ".sh", ".css", ".sql"}
)
AGGREGATE_STEMS = frozenset({"utils", "helpers", "common", "misc"})
EXCLUDED_DIRECTORIES = frozenset({"generated", "node_modules", "dist", "vendor", "__generated__"})
TEST_DIRECTORIES = frozenset({"tests", "test", "__tests__"})
TEST_NAME = re.compile(
    r"(^test_.*\.py$|_test\.(py|go)$|\.(test|spec)\.[cm]?[jt]sx?$|^conftest\.py$)"
)
GENERATED_NAME = re.compile(r"(\.min\.[a-z]+$|\.generated\.[a-z]+$|\.d\.ts$)")


def is_code(name: str) -> bool:
    """Funkcja rozpoznaje plik źródłowy podlegający limitom: nie generowany, nie z katalogów
    zależności."""
    path = PurePosixPath(name)
    if path.suffix not in CODE_SUFFIXES or GENERATED_NAME.search(path.name):
        return False
    return not EXCLUDED_DIRECTORIES & set(path.parts)


def is_scaffold(name: str) -> bool:
    """Plik kopiowany z szablonu szkieletu: nie jest kodem zmiany."""
    return name in MANAGED_FILES or name == ESLINT_FILE


def is_test(name: str) -> bool:
    path = PurePosixPath(name)
    return bool(TEST_DIRECTORIES & set(path.parts[:-1]) or TEST_NAME.search(path.name))


def line_count(file: Path) -> int:
    with file.open("rb") as handle:
        return sum(1 for _ in handle)


def check_file_sizes(directory: Path, tracked: list[str]) -> list[str]:
    """Limity wynoszą: pliki ≤ 400 linii, testy ≤ 600, pliki zbiorcze (`utils`, `helpers`, …) ≤
    150."""
    findings = []
    for name in sorted(tracked):
        file = directory / name
        if not is_code(name) or not file.is_file():
            continue
        lines = line_count(file)
        limit = MAX_TEST_FILE_LINES if is_test(name) else MAX_FILE_LINES
        if lines > limit:
            findings.append(f"rozmiar: plik {name} ma {lines} linii (limit {limit})")
        elif PurePosixPath(name).stem in AGGREGATE_STEMS and lines > MAX_AGGREGATE_FILE_LINES:
            findings.append(
                f"rozmiar: plik zbiorczy {name} ma {lines} linii (limit {MAX_AGGREGATE_FILE_LINES})"
            )
    return findings


def merge_base(directory: Path, base: str) -> str | None:
    """Wspólny przodek `HEAD` i gałęzi bazowej albo `None`, gdy gałęzi nie ma w klonie."""
    result = run_command(["git", "merge-base", base, "HEAD"], directory, limit_s=60)
    return result.output.strip() if result.ok else None


def pull_request_code_lines(directory: Path, base_commit: str) -> int:
    """Funkcja zwraca zmienione linie kodu (dodane i usunięte) od `base_commit`, bez testów, plików
    generowanych i plików szablonu."""
    result = run_command(
        ["git", "diff", "--relative", "--numstat", "-z", base_commit, "HEAD"],
        directory,
        limit_s=60,
    )
    if not result.ok:
        raise UsageError(f"git diff nie powiodło się: {result.output.strip()}")
    total = 0
    for entry in result.output.split("\0"):
        parts = entry.split("\t", 2)
        counted = len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit()
        if counted and is_code(parts[2]) and not is_test(parts[2]) and not is_scaffold(parts[2]):
            total += int(parts[0]) + int(parts[1])
    return total


def check_pull_request_size(directory: Path, base: str) -> list[str]:
    """PR ≤ 400 zmienionych linii kodu (kontrola „Układ i rozmiar kodu”); brak gałęzi bazowej jest
    uwagą."""
    commit = merge_base(directory, base)
    if commit is None:
        return [f"rozmiar PR: nie można ustalić wspólnego przodka z `{base}`"]
    lines = pull_request_code_lines(directory, commit)
    if lines > MAX_PULL_REQUEST_CODE_LINES:
        return [f"rozmiar PR: {lines} zmienionych linii kodu (limit {MAX_PULL_REQUEST_CODE_LINES})"]
    return []

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
