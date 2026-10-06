"""Budowa artefaktu modułu builder: koła Pythona i paczka interfejsu."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WHEEL_PACKAGES = (
    "nexus-builder-domain",
    "nexus-builder-api",
    "builder-api-process",
    "builder-hosting-process",
    "builder-worker-process",
)
BUILD_STEPS: tuple[tuple[str, ...], ...] = (
    *(
        ("uv", "build", "--package", package, "--wheel", "--out-dir", "dist/wheels")
        for package in WHEEL_PACKAGES
    ),
    ("pnpm", "--filter", "@nexus/builder-ui", "run", "build"),
)


def main() -> int:
    for step in BUILD_STEPS:
        completed = subprocess.run(step, cwd=ROOT, check=False)
        if completed.returncode != 0:
            return completed.returncode
    return 0


if __name__ == "__main__":
    sys.exit(main())
