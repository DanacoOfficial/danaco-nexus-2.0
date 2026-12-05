# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
#
# Module:           deploy/ai/build_artifact.py
# Responsibility:   Implements build_artifact.
# Dependencies:     none
# Author:           Danaco Official
# Version:          1.0.0, 2026-12-05
# License:          see the LICENSE file or https://www.danaco-group.pl
"""Budowa artefaktów elementu ai: koła pakietów Pythona usług i bibliotek oraz interfejsy
TypeScript.

Uruchamiać z dowolnego katalogu: `python3 deploy/ai/build_artifact.py`. Koła trafiają do
`dist/ai/wheels/` w korzeniu repozytorium.
"""

from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COMPONENT_GLOBS = ("services/ai-*", "packages/ai-*")
WHEELS_DIRECTORY = "dist/ai/wheels"


def wheel_packages(root: Path = ROOT) -> tuple[str, ...]:
    """Funkcja zwraca nazwy dystrybucji wszystkich składników Pythona elementu ai (katalogi z
    `pyproject.toml`)."""
    manifests = sorted(
        manifest
        for pattern in COMPONENT_GLOBS
        for manifest in root.glob(f"{pattern}/pyproject.toml")
    )
    return tuple(
        tomllib.loads(manifest.read_text(encoding="utf-8"))["project"]["name"]
        for manifest in manifests
    )


def build_steps(root: Path = ROOT) -> tuple[tuple[str, ...], ...]:
    return (
        *(
            ("uv", "build", "--package", package, "--wheel", "--out-dir", WHEELS_DIRECTORY)
            for package in wheel_packages(root)
        ),
        ("pnpm", "--filter", "./packages/ai-*", "--if-present", "run", "build"),
    )


def main() -> int:
    for step in build_steps():
        completed = subprocess.run(step, cwd=ROOT, check=False)
        if completed.returncode != 0:
            return completed.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())

# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# Support: support@danaco-group.pl
