# Copyright (c) 2026 Danaco Official | Danaco Holding Group Sp. z o.o. All rights reserved.
# Use is subject to license terms: see the LICENSE file or https://www.danaco-group.pl
# https://github.com/DanacoOfficial | support@danaco-group.pl
"""Budowa artefaktu całej aplikacji nexus-ai: koła wszystkich pakietów Pythona i interfejsy."""

from __future__ import annotations

import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def wheel_packages(root: Path = ROOT) -> tuple[str, ...]:
    """Nazwy wszystkich członków przestrzeni uv — wydanie obejmuje każdy moduł aplikacji."""
    workspace = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    members = workspace["tool"]["uv"]["workspace"]["members"]
    return tuple(
        tomllib.loads((root / member / "pyproject.toml").read_text(encoding="utf-8"))["project"][
            "name"
        ]
        for member in members
    )


def build_steps(root: Path = ROOT) -> tuple[tuple[str, ...], ...]:
    return (
        *(
            ("uv", "build", "--package", package, "--wheel", "--out-dir", "dist/wheels")
            for package in wheel_packages(root)
        ),
        ("pnpm", "--recursive", "--if-present", "run", "build"),
    )


def main() -> int:
    for step in build_steps():
        completed = subprocess.run(step, cwd=ROOT, check=False)
        if completed.returncode != 0:
            return completed.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
