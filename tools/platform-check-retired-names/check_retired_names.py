# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           tools/platform-check-retired-names/check_retired_names.py
# Responsibility:   Implements check_retired_names.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Kontrola nazw wycofanych (overview.md, rozdział „Kontrola zgodności dokumentacji i kodu”).

Każdy wiersz pliku wzorców (domyślnie contracts/schemas/retired-names.txt, zmienna DANACO_NEXUS_2_RETIRED_NAMES_FILE) to jedno wyrażenie regularne.
Wyjątki (materiał negatywnych testów, pliki blokad, liczby bez związku z portami)
wymienia contracts/schemas/retired-names-exceptions.txt: wiersz `ścieżka` wyłącza plik
albo katalog (wzorzec glob), wiersz `ścieżka :: wyrażenie` wyłącza tylko pasujące wiersze pliku.
Kod wyjścia: 0 - brak trafień, 1 - są trafienia, 2 - błąd użycia.
"""

import argparse
import fnmatch
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PATTERNS_FILE = Path(
    os.environ.get("DANACO_NEXUS_2_RETIRED_NAMES_FILE", ROOT / "contracts" / "schemas" / "retired-names.txt")
)
EXCEPTIONS_FILE = Path(
    os.environ.get(
        "DANACO_NEXUS_2_RETIRED_NAMES_EXCEPTIONS_FILE", ROOT / "contracts" / "schemas" / "retired-names-exceptions.txt"
    )
)
CHECKED_DIRECTORIES = (
    "contracts",
    "services/platform-server",
    "tools/platform-check-retired-names",
    "tools/release-pipeline",
    "tests/contract",
    "tests/integration/platform",
    "packages/api-contracts-python",
    "packages/api-contracts-ts",
    "packages/app-contract-python",
    "packages/app-contract-ts",
    "packages/events-python",
    "packages/events-ts",
)
SKIPPED_DIRECTORIES = {".git", "node_modules", ".venv", "__pycache__", "dist", ".pytest_cache"}


def load_patterns(path: Path) -> list[re.Pattern[str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    return [re.compile(line) for line in lines if line.strip()]


def load_exceptions(path: Path) -> list[tuple[str, re.Pattern[str] | None]]:
    exceptions = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        glob, _, expression = line.partition(" :: ")
        exceptions.append((glob.strip(), re.compile(expression) if expression else None))
    return exceptions


def is_excepted(file: Path, line: str, exceptions) -> bool:
    relative = (
        file.resolve().relative_to(ROOT).as_posix() if file.resolve().is_relative_to(ROOT) else None
    )
    if relative is None:
        return False
    for glob, expression in exceptions:
        matches_path = fnmatch.fnmatch(relative, glob) or fnmatch.fnmatch(
            relative, glob.rstrip("/") + "/*"
        )
        if matches_path and (expression is None or expression.search(line)):
            return True
    return False


def files_to_check(path: Path, excluded: set[Path]):
    if path.is_file():
        candidates = [path]
    else:
        candidates = (
            p
            for p in sorted(path.rglob("*"))
            if p.is_file() and not SKIPPED_DIRECTORIES.intersection(p.parts)
        )
    for candidate in candidates:
        if candidate.resolve() not in excluded:
            yield candidate


def find_matches(
    paths: list[Path], patterns: list[re.Pattern[str]], excluded: set[Path], exceptions=()
):
    for path in paths:
        for file in files_to_check(path, excluded):
            try:
                text = file.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            for number, line in enumerate(text.splitlines(), start=1):
                for pattern in patterns:
                    if pattern.search(line) and not is_excepted(file, line, exceptions):
                        yield file, number, pattern.pattern, line.strip()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "paths", nargs="*", type=Path, default=[ROOT / name for name in CHECKED_DIRECTORIES]
    )
    parser.add_argument("--patterns", type=Path, default=PATTERNS_FILE)
    parser.add_argument("--exceptions", type=Path, default=EXCEPTIONS_FILE)
    args = parser.parse_args(argv)
    if not args.patterns.is_file():
        print(f"brak pliku wzorców: {args.patterns}", file=sys.stderr)
        return 2
    patterns = load_patterns(args.patterns)
    exceptions = load_exceptions(args.exceptions) if args.exceptions.is_file() else []
    excluded = {
        args.patterns.resolve(),
        args.exceptions.resolve(),
        Path(__file__).resolve(),
    }
    count = 0
    for file, number, _pattern, line in find_matches(args.paths, patterns, excluded, exceptions):
        count += 1
        print(f"{file}:{number}: {line[:160]}")
    return 1 if count else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
